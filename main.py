#!/usr/bin/env python3
"""One Image: Santa's Reindeer Caught Napping on the Job.

A wordless, funny Christmas Eve picture drawn with the Python standard
library only (a tiny software rasterizer + a hand-rolled PNG writer).

The gag, readable at a glance:
  * One big reindeer lies curled up fast asleep in the snow, head resting
    on his folded front legs, red nightcap flopped over one eye, red
    Rudolph nose, closed eye, a half-eaten carrot dropped by his muzzle.
  * His harness is HALF ON: one strap still crosses his back with its
    gold buckle, the other strap has slipped off and lies in the snow,
    its reins sagging in a slack curve across the snow toward the sleigh.
  * The sleigh waits at the right, loaded with presents, lantern glowing.
  * Little Santa stands beside the sleigh, hands on hips, head tilted,
    caught mid-sigh at the reindeer who nodded off on the biggest night
    of the year.

No written words anywhere in the picture. 1024x1024, well under 1 MiB.
Writes to $MAKEFUN_OUTPUT_DIR/entry.png (default: current directory).
"""

import math
import os
import random
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
SKY_TOP = (13, 22, 54)
SKY_MID = (30, 52, 96)
SKY_LOW = (64, 92, 140)
GLOW = (255, 176, 92)          # warm amber horizon glow
MOON = (255, 244, 214)
MOON_HALO = (255, 236, 190)
SNOW_TOP = (226, 236, 248)
SNOW_LOW = (190, 208, 232)
SNOW_SHADOW = (168, 188, 220)
PINE = (26, 64, 52)
PINE_DARK = (18, 46, 38)
PINE_SNOW = (228, 238, 248)
FUR = (138, 90, 51)
FUR_DARK = (104, 64, 34)
FUR_LIGHT = (198, 152, 106)
MUZZLE = (214, 176, 132)
ANTLER = (92, 58, 30)
NOSE = (196, 48, 44)
NOSE_GLOW = (255, 96, 84)
HOOF = (52, 38, 28)
HARNESS = (122, 30, 30)
HARNESS_GOLD = (232, 182, 76)
REIN = (74, 48, 30)
SLEIGH_RED = (176, 42, 42)
SLEIGH_DARK = (128, 26, 26)
SLEIGH_GOLD = (232, 182, 76)
RUNNER = (64, 52, 44)
SANTA_RED = (186, 44, 40)
SANTA_SKIN = (244, 205, 170)
BEARD = (244, 244, 240)
NIGHTCAP = (186, 44, 40)
LANTERN = (255, 190, 92)
CARROT = (232, 122, 40)
LEAF = (74, 140, 70)
STAR = (255, 255, 240)

# ---------------------------------------------------------------- raster
buf = bytearray(W * H * 3)


def _off(x, y):
    return (y * W + x) * 3


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = _off(x, y)
        buf[o] = c[0]
        buf[o + 1] = c[1]
        buf[o + 2] = c[2]


def blend(x, y, c, a):
    """Alpha-blend colour c (alpha 0..1) over the pixel at x, y."""
    if 0 <= x < W and 0 <= y < H and a > 0:
        o = _off(x, y)
        if a >= 1:
            buf[o] = c[0]
            buf[o + 1] = c[1]
            buf[o + 2] = c[2]
        else:
            b = 1.0 - a
            buf[o] = int(c[0] * a + buf[o] * b)
            buf[o + 1] = int(c[1] * a + buf[o + 1] * b)
            buf[o + 2] = int(c[2] * a + buf[o + 2] * b)


def hline(x0, x1, y, c):
    x0 = int(x0)
    x1 = int(x1)
    y = int(y)
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    row = bytes(c) * (x1 - x0 + 1)
    o = _off(x0, y)
    buf[o:o + len(row)] = row


def hline_blend(x0, x1, y, c, a):
    x0 = int(x0)
    x1 = int(x1)
    y = int(y)
    if y < 0 or y >= H or a <= 0:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    for x in range(x0, x1 + 1):
        blend(x, y, c, a)


def fill_circle(cx, cy, r, c):
    cx = int(cx)
    cy = int(cy)
    r = int(r)
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hline(cx - dx, cx + dx, cy + dy, c)


def fill_circle_blend(cx, cy, r, c, a):
    cx = int(cx)
    cy = int(cy)
    r = int(r)
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hline_blend(cx - dx, cx + dx, cy + dy, c, a)


def fill_ellipse(cx, cy, rx, ry, c):
    cx = int(cx)
    cy = int(cy)
    rx = int(rx)
    ry = int(ry)
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        hline(cx - dx, cx + dx, cy + dy, c)


def fill_ellipse_blend(cx, cy, rx, ry, c, a):
    cx = int(cx)
    cy = int(cy)
    rx = int(rx)
    ry = int(ry)
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        hline_blend(cx - dx, cx + dx, cy + dy, c, a)


def fill_poly(points, c):
    """Scanline polygon fill (even-odd). Points: list of (x, y)."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(H - 1, int(math.floor(max(ys))))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            if (y0p <= y < y1p) or (y1p <= y < y0p):
                t = (y - y0p) / float(y1p - y0p)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, c)


def thick_line(x0, y0, x1, y1, w, c):
    """A line of width w drawn as a filled quad + round caps."""
    dx = x1 - x0
    dy = y1 - y0
    L = math.hypot(dx, dy)
    if L == 0:
        fill_circle(x0, y0, w / 2, c)
        return
    nx = -dy / L * w / 2.0
    ny = dx / L * w / 2.0
    fill_poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
               (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    fill_circle(x0, y0, w / 2, c)
    fill_circle(x1, y1, w / 2, c)


def thick_polyline(pts, w, c):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c)


def quad_bezier(p0, p1, p2, steps=40):
    out = []
    for i in range(steps + 1):
        t = i / float(steps)
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((x, y))
    return out


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- sky
HORIZON = 640
for y in range(HORIZON):
    t = y / float(HORIZON)
    if t < 0.55:
        col = lerp(SKY_TOP, SKY_MID, t / 0.55)
    else:
        col = lerp(SKY_MID, SKY_LOW, (t - 0.55) / 0.45)
    hline(0, W - 1, y, col)

# warm amber glow low on the horizon, strongest behind the sleigh (right)
for gy in range(420, HORIZON):
    t = (gy - 420) / float(HORIZON - 420)          # 0 top -> 1 horizon
    a = 0.10 + 0.42 * t * t
    hline_blend(0, W - 1, gy, GLOW, a * 0.55)

# moon + halo, top left
fill_circle_blend(178, 148, 118, MOON_HALO, 0.16)
fill_circle_blend(178, 148, 92, MOON_HALO, 0.22)
fill_circle(178, 148, 66, MOON)
fill_circle_blend(158, 132, 12, (226, 214, 180), 0.55)
fill_circle_blend(196, 168, 9, (226, 214, 180), 0.55)
fill_circle_blend(188, 122, 7, (226, 214, 180), 0.55)

# stars (deterministic)
rng = random.Random(20261220)
for _ in range(90):
    sx = rng.randint(8, W - 8)
    sy = rng.randint(8, 560)
    r = rng.choice([1, 1, 2, 2, 3])
    a = rng.uniform(0.5, 1.0)
    if r == 1:
        blend(sx, sy, STAR, a)
    else:
        fill_circle_blend(sx, sy, r, STAR, a * 0.85)

# ---------------------------------------------------------------- distant pines
def pine_tree(cx, base_y, h, wdt, col, snow=True):
    """A simple snow-capped pine: three stacked triangles + trunk."""
    fill_poly([(cx - 7, base_y), (cx + 7, base_y),
               (cx + 5, base_y - 14), (cx - 5, base_y - 14)], (58, 42, 30))
    tiers = [(h * 0.34, 0.62), (h * 0.62, 0.78), (h * 0.92, 1.0)]
    y = base_y - 10
    for th, tw in tiers:
        fill_poly([(cx - wdt * tw / 2, y), (cx + wdt * tw / 2, y),
                   (cx, y - th)], col)
        if snow:
            fill_poly([(cx - wdt * tw * 0.30, y - th * 0.72),
                       (cx + wdt * tw * 0.30, y - th * 0.72),
                       (cx, y - th)], PINE_SNOW)
        y -= th * 0.62


for tx, th, tw in [(60, 150, 110), (150, 110, 84), (950, 170, 120),
                   (1010, 120, 90), (700, 96, 74), (330, 88, 68),
                   (880, 100, 76)]:
    pine_tree(tx, HORIZON + 6, th, tw, PINE_DARK, snow=False)

# ---------------------------------------------------------------- snow ground
for y in range(HORIZON, H):
    t = (y - HORIZON) / float(H - HORIZON)
    hline(0, W - 1, y, lerp(SNOW_TOP, SNOW_LOW, t))

# soft drifts
fill_ellipse_blend(180, 1000, 420, 90, SNOW_SHADOW, 0.35)
fill_ellipse_blend(820, 1010, 460, 80, SNOW_SHADOW, 0.30)
fill_ellipse_blend(520, 700, 300, 42, (255, 255, 255), 0.5)
fill_ellipse_blend(120, 760, 220, 34, (255, 255, 255), 0.45)

# sparkle dots on the snow
for _ in range(120):
    sx = rng.randint(4, W - 4)
    sy = rng.randint(HORIZON + 10, H - 4)
    blend(sx, sy, (255, 255, 255), rng.uniform(0.35, 0.8))

# ---------------------------------------------------------------- foreground pines (frame)
pine_tree(10, 1000, 330, 170, PINE)
pine_tree(1022, 1000, 340, 150, PINE_DARK)
pine_tree(70, 1010, 200, 130, PINE_DARK)

# ================================================================ SLEIGH
# Sleigh body: a swooping red boat shape with a curled front.
SL = 770   # sleigh centre x
SY = 742   # sleigh body centre y
fill_ellipse(SL, SY, 168, 62, SLEIGH_RED)
fill_poly([(SL - 168, SY - 10), (SL + 150, SY - 26), (SL + 168, SY + 6),
           (SL + 120, SY + 58), (SL - 140, SY + 58)], SLEIGH_RED)
# high back on the left (driver's side)
fill_poly([(SL - 172, SY - 8), (SL - 128, SY - 8), (SL - 118, SY - 92),
           (SL - 158, SY - 92)], SLEIGH_RED)
fill_circle(SL - 138, SY - 92, 22, SLEIGH_RED)
# front curl: a gold-rimmed scroll at the prow
fill_circle(SL + 158, SY - 30, 30, SLEIGH_GOLD)
fill_circle(SL + 158, SY - 30, 23, SLEIGH_RED)
fill_circle(SL + 158, SY - 30, 9, SLEIGH_DARK)
# gold trim along the top edge
thick_line(SL - 168, SY - 12, SL + 150, SY - 28, 7, SLEIGH_GOLD)
thick_line(SL - 158, SY - 92, SL - 118, SY - 92, 6, SLEIGH_GOLD)
# dark under-shadow
fill_ellipse_blend(SL, SY + 52, 150, 16, SLEIGH_DARK, 0.5)
# runners: two long curved blades with upturned fronts
runner_pts = quad_bezier((SL - 185, SY + 74), (SL - 40, SY + 96),
                         (SL + 185, SY + 62), 40)
thick_polyline(runner_pts, 9, RUNNER)
fill_circle(SL + 185, SY + 62, 9, RUNNER)
thick_line(SL - 120, SY + 62, SL - 120, SY + 88, 8, RUNNER)
thick_line(SL + 40, SY + 62, SL + 40, SY + 90, 8, RUNNER)
thick_line(SL + 130, SY + 52, SL + 130, SY + 80, 8, RUNNER)

# gift sack bulging out of the sleigh
fill_ellipse(SL - 30, SY - 52, 74, 46, (96, 74, 52))
fill_ellipse(SL - 30, SY - 58, 60, 34, (116, 90, 64))
thick_line(SL - 30, SY - 92, SL - 30, SY - 70, 7, HARNESS_GOLD)
fill_circle(SL - 30, SY - 94, 8, HARNESS_GOLD)

# wrapped presents poking out of the sack
def present(cx, cy, s, col, ribbon):
    fill_poly([(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s),
               (cx - s, cy + s)], col)
    thick_line(cx, cy - s, cx, cy + s, 7, ribbon)
    thick_line(cx - s, cy, cx + s, cy, 7, ribbon)
    fill_circle(cx - 9, cy - s - 4, 8, ribbon)
    fill_circle(cx + 9, cy - s - 4, 8, ribbon)


present(SL - 78, SY - 96, 24, (46, 130, 92), (232, 182, 76))
present(SL + 22, SY - 104, 20, (140, 60, 140), (255, 220, 120))
present(SL + 72, SY - 88, 17, (52, 140, 84), (255, 220, 120))

# lantern on the sleigh's front curl: warm glow + little lamp
fill_circle_blend(SL + 158, SY - 78, 64, LANTERN, 0.20)
fill_circle_blend(SL + 158, SY - 78, 40, LANTERN, 0.30)
fill_circle(SL + 158, SY - 78, 22, LANTERN)
fill_poly([(SL + 146, SY - 100), (SL + 170, SY - 100),
           (SL + 166, SY - 56), (SL + 150, SY - 56)], (52, 40, 30))
fill_circle(SL + 158, SY - 102, 8, (52, 40, 30))
thick_line(SL + 158, SY - 58, SL + 158, SY - 44, 5, (52, 40, 30))

# ================================================================ SANTA
# Small Santa beside the sleigh, hands on hips, head tilted at the napper.
SX = 560
SY2 = 700  # Santa's feet on the snow
# boots
fill_ellipse(SX - 14, SY2 - 8, 16, 9, HOOF)
fill_ellipse(SX + 16, SY2 - 8, 16, 9, HOOF)
# coat: a wide red trapezoid, slightly leaning toward the reindeer
fill_poly([(SX - 34, SY2 - 14), (SX + 36, SY2 - 14), (SX + 26, SY2 - 108),
           (SX - 26, SY2 - 108)], SANTA_RED)
# white fur trim at hem + cuffs
thick_line(SX - 34, SY2 - 16, SX + 36, SY2 - 16, 9, BEARD)
# belt
thick_line(SX - 30, SY2 - 52, SX + 31, SY2 - 52, 10, (40, 28, 22))
fill_poly([(SX - 9, SY2 - 61), (SX + 9, SY2 - 61), (SX + 9, SY2 - 43),
           (SX - 9, SY2 - 43)], SLEIGH_GOLD)
# arms akimbo: shoulders out, hands planted on hips
thick_line(SX - 24, SY2 - 100, SX - 48, SY2 - 66, 13, SANTA_RED)
thick_line(SX - 48, SY2 - 66, SX - 30, SY2 - 54, 13, SANTA_RED)
thick_line(SX + 26, SY2 - 100, SX + 50, SY2 - 66, 13, SANTA_RED)
thick_line(SX + 50, SY2 - 66, SX + 32, SY2 - 54, 13, SANTA_RED)
fill_circle(SX - 30, SY2 - 52, 9, SANTA_SKIN)
fill_circle(SX + 32, SY2 - 52, 9, SANTA_SKIN)
# head, tilted a little toward the reindeer (hat flops left)
fill_circle(SX + 2, SY2 - 132, 26, SANTA_SKIN)
# beard: a big white cloud under the face
fill_ellipse(SX + 2, SY2 - 112, 26, 18, BEARD)
fill_circle(SX - 14, SY2 - 118, 12, BEARD)
fill_circle(SX + 16, SY2 - 118, 12, BEARD)
# eyes: two small dots, looking left at the reindeer
fill_circle(SX - 8, SY2 - 136, 3, (30, 22, 18))
fill_circle(SX + 6, SY2 - 136, 3, (30, 22, 18))
# red hat with white brim, tip flopping left
fill_poly([(SX - 22, SY2 - 146), (SX + 26, SY2 - 146), (SX + 10, SY2 - 172),
           (SX - 14, SY2 - 172)], SANTA_RED)
fill_circle(SX - 16, SY2 - 170, 9, BEARD)
thick_line(SX - 24, SY2 - 146, SX + 28, SY2 - 146, 10, BEARD)

# ================================================================ REINDEER
# The star of the picture: big, lying curled up asleep, centre-left.
# Body: a long low ellipse, haunch higher at the rear.
BX, BY = 450, 800
fill_ellipse(BX, BY, 252, 118, FUR)
fill_ellipse(BX + 90, BY - 18, 150, 96, FUR)          # haunch
fill_ellipse(BX - 40, BY + 52, 190, 58, FUR_LIGHT)    # pale belly
fill_ellipse(BX + 170, BY + 30, 90, 62, FUR_DARK)     # rear shadow
# tail: a little cream puff at the rear
fill_circle(BX + 246, BY - 30, 22, (240, 228, 210))
fill_circle(BX + 252, BY - 38, 13, (240, 228, 210))

# hind leg folded flat under the body
fill_ellipse(BX + 150, BY + 108, 96, 22, FUR_DARK)
fill_ellipse(BX + 196, BY + 106, 26, 18, HOOF)

# front legs folded forward, crossed, head resting on them
thick_line(BX - 210, BY + 96, BX - 60, BY + 104, 34, FUR)
thick_line(BX - 200, BY + 112, BX - 70, BY + 116, 30, FUR_DARK)
fill_ellipse(BX - 208, BY + 100, 26, 20, HOOF)
fill_ellipse(BX - 198, BY + 116, 24, 18, HOOF)

# neck + head, lowered to the snow, resting on the front legs
fill_ellipse(BX - 178, BY + 8, 74, 62, FUR)           # neck
fill_circle(BX - 218, BY - 6, 78, FUR)                # head
fill_ellipse(BX - 268, BY + 22, 64, 44, MUZZLE)       # muzzle
fill_ellipse(BX - 252, BY + 30, 34, 20, (232, 196, 152))  # chin
# Rudolph nose, glowing red at the tip of the muzzle
fill_circle_blend(BX - 322, BY + 14, 26, NOSE_GLOW, 0.35)
fill_circle(BX - 322, BY + 14, 17, NOSE)
fill_circle(BX - 328, BY + 8, 5, (255, 150, 140))
# closed eye: a soft downward curve + three lashes
eye_pts = quad_bezier((BX - 246, BY - 22), (BX - 228, BY - 10),
                      (BX - 206, BY - 22), 16)
thick_polyline(eye_pts, 6, (52, 34, 20))
for lx, ly in [(BX - 240, BY - 14), (BX - 226, BY - 10), (BX - 212, BY - 14)]:
    thick_line(lx, ly, lx - 4, ly + 10, 4, (52, 34, 20))
# ear, flopped back
fill_ellipse(BX - 168, BY - 58, 34, 16, FUR_DARK)
fill_ellipse(BX - 168, BY - 56, 20, 9, MUZZLE)

# antlers: big branching beams rising from the head
def antler(bx, by, lean, scale=1.0):
    tip = (bx + lean * 70 * scale, by - 120 * scale)
    mid = (bx + lean * 34 * scale, by - 62 * scale)
    thick_line(bx, by, mid[0], mid[1], 15, ANTLER)
    thick_line(mid[0], mid[1], tip[0], tip[1], 12, ANTLER)
    # tines
    thick_line(mid[0], mid[1],
               mid[0] + lean * 44 * scale, mid[1] - 18 * scale, 9, ANTLER)
    thick_line(tip[0], tip[1],
               tip[0] + lean * 34 * scale, tip[1] - 26 * scale, 8, ANTLER)
    thick_line(tip[0], tip[1],
               tip[0] - lean * 30 * scale, tip[1] - 22 * scale, 8, ANTLER)


antler(BX - 232, BY - 62, -1, 1.0)
antler(BX - 196, BY - 70, 1, 0.85)

# nightcap: red cap over the head, tip flopping down past the ear,
# white pompom dangling by the cheek
fill_poly([(BX - 272, BY - 52), (BX - 178, BY - 66), (BX - 150, BY - 96),
           (BX - 210, BY - 108), (BX - 252, BY - 92)], NIGHTCAP)
fill_circle(BX - 148, BY - 98, 14, BEARD)
thick_line(BX - 272, BY - 50, BX - 180, BY - 64, 8, BEARD)
# a second sleep cue: one soft blue "sleep puff" above the nose? No text,
# so instead a faint warm breath cloud in the cold air by the muzzle.
fill_ellipse_blend(BX - 336, BY + 46, 26, 12, (220, 232, 248), 0.45)
fill_ellipse_blend(BX - 344, BY + 52, 18, 9, (220, 232, 248), 0.35)

# half-eaten carrot dropped by the muzzle
fill_poly([(BX - 296, BY + 96), (BX - 252, BY + 92), (BX - 258, BY + 108),
           (BX - 290, BY + 110)], CARROT)
fill_circle(BX - 252, BY + 96, 6, CARROT)
thick_line(BX - 300, BY + 94, BX - 312, BY + 82, 6, LEAF)
thick_line(BX - 298, BY + 96, BX - 306, BY + 80, 6, LEAF)

# HARNESS, half on:
# strap 1 still on: a diagonal band across the body + gold buckle
thick_line(BX - 30, BY - 108, BX + 30, BY + 96, 16, HARNESS)
fill_poly([(BX - 16, BY - 16), (BX + 6, BY - 22), (BX + 12, BY + 2),
           (BX - 10, BY + 8)], HARNESS_GOLD)
# a second band over the shoulder (still on)
thick_line(BX - 150, BY - 92, BX - 96, BY + 108, 14, HARNESS)
# strap 2 slipped off: lies loose on the snow in front of the reindeer,
# its buckle glinting, the strap end curling
strap_pts = quad_bezier((BX - 120, BY + 96), (BX - 60, BY + 158),
                        (BX + 60, BY + 150), 30)
thick_polyline(strap_pts, 13, HARNESS)
fill_poly([(BX + 52, BY + 138), (BX + 76, BY + 142), (BX + 72, BY + 162),
           (BX + 48, BY + 158)], HARNESS_GOLD)
fill_circle(BX + 78, BY + 150, 7, HARNESS_GOLD)

# reins: slack, sagging onto the snow, trailing from the harness to the
# sleigh — the line that says "the sleigh is waiting and going nowhere"
rein_pts = quad_bezier((BX + 120, BY + 60), (BX + 330, BY + 150),
                       (SL - 150, SY + 40), 48)
thick_polyline(rein_pts, 7, REIN)
# a second loose rein loop on the snow
rein2 = quad_bezier((BX + 130, BY + 80), (BX + 300, BY + 190),
                    (SL - 190, SY + 90), 40)
thick_polyline(rein2, 6, REIN)

# ---------------------------------------------------------------- snowflakes
for _ in range(70):
    fx = rng.randint(6, W - 6)
    fy = rng.randint(6, H - 6)
    r = rng.choice([2, 2, 3, 3, 4])
    fill_circle_blend(fx, fy, r, (255, 255, 255), rng.uniform(0.5, 0.95))

# ---------------------------------------------------------------- PNG writer
def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
