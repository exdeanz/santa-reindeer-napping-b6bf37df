#!/usr/bin/env python3
"""One Image: Santa's Reindeer Caught Napping on the Job (entry v2).

Wordless Christmas Eve picture, drawn with the Python standard library
only (hand-rolled rasterizer + PNG writer, no Pillow, no system fonts).

Staging (revised after review: clean separation, nothing occludes anything):
a big reindeer lies curled up fast asleep in the left foreground, red
nightcap flopped over one eye, closed eye with lashes, glowing red
Rudolph nose, a half-eaten carrot dropped by the muzzle and a faint breath
puff in the cold air. His harness is HALF ON: one dark-red strap still
crosses his back with a gold buckle, the second strap has slipped off and
lies loose on the snow with its buckle glinting, and the reins droop in a
slack curve down onto the snow. Little Santa stands on open snow between
the reindeer and the sleigh, hands on hips, staring at the reindeer who
nodded off on the biggest night of the year. The red sleigh waits at the
right, fully visible, loaded with a gift sack and wrapped presents, a
lantern glowing on its front scroll. Moon, stars, snow and pines; warm
amber glow on the horizon.

Writes entry.png (1024x1024, well under 1 MiB) to $MAKEFUN_OUTPUT_DIR
(default: the current directory). Exits 0 with no console errors.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
img = bytearray(W * H * 3)


def hline(x0, x1, y, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    for x in range(x0, x1 + 1):
        i = (y * W + x) * 3
        img[i], img[i + 1], img[i + 2] = c


def circle(cx, cy, r, c):
    r = int(r)
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hline(cx - dx, cx + dx, cy + dy, c)


def ellipse(cx, cy, rx, ry, c):
    rx = int(rx)
    ry = int(ry)
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / (ry * ry) if ry else 0
        dx = int(rx * math.sqrt(max(0.0, t)))
        hline(cx - dx, cx + dx, cy + dy, c)


def poly(pts, c):
    ys = [int(p[1]) for p in pts]
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(int(xs[i]), int(xs[i + 1]), y, c)


def seg(x0, y0, x1, y1, w, c):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2) + 1)
    for i in range(n + 1):
        t = i / n
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t),
               max(1, w // 2), c)


def curve(pts, w, c):
    for a, b in zip(pts, pts[1:]):
        seg(a[0], a[1], b[0], b[1], w, c)


def rect(x, y, w, h, c):
    for yy in range(y, y + h):
        hline(x, x + w - 1, yy, c)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw():
    rnd = random.Random(20261220)

    # ---- night sky with a warm amber band at the horizon ----
    stops = [(0.00, (12, 24, 56)), (0.50, (28, 50, 94)),
             (0.75, (62, 66, 108)), (0.92, (150, 104, 88)),
             (1.00, (214, 148, 80))]
    for y in range(0, 622):
        t = y / 621
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                tt = (t - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                hline(0, W - 1, y, lerp(stops[i][1], stops[i + 1][1], tt))
                break

    # ---- stars ----
    for _ in range(150):
        x = rnd.randint(0, 1023)
        y = rnd.randint(0, 560)
        r = rnd.choice([1, 1, 2])
        b = rnd.randint(180, 255)
        circle(x, y, r, (b, b, min(255, b + 10)))

    # ---- moon, top left, with halo and craters ----
    circle(170, 150, 128, (16, 30, 66))
    circle(170, 150, 112, (24, 42, 82))
    circle(170, 150, 96, (245, 238, 218))
    for (cx, cy, r) in [(140, 120, 12), (195, 175, 9), (170, 195, 7),
                        (205, 125, 6)]:
        circle(cx, cy, r, (228, 220, 196))

    # ---- snow ground with soft drifts and sparkles ----
    for y in range(622, H):
        t = (y - 622) / (H - 622)
        hline(0, W - 1, y, lerp((214, 226, 240), (232, 240, 248), t))
    ellipse(180, 1010, 320, 60, (226, 235, 246))
    ellipse(820, 1000, 360, 70, (222, 232, 244))
    ellipse(520, 640, 420, 26, (206, 219, 236))
    for _ in range(90):
        circle(rnd.randint(0, 1023), rnd.randint(640, 1020), 1,
               (255, 255, 255))

    # ---- pines, small white tips only ----
    def pine(x, base, h, w, col):
        seg(x, base - h, x, base, 10, (70, 48, 32))
        for k in range(3):
            yy = base - h + k * (h // 3)
            ww = w * (0.45 + 0.28 * k)
            poly([(x, yy), (x - ww, yy + h // 3 + 14),
                  (x + ww, yy + h // 3 + 14)], col)
            if k == 0:
                poly([(x, yy), (x - ww * 0.45, yy + (h // 3 + 14) * 0.45),
                      (x + ww * 0.45, yy + (h // 3 + 14) * 0.45)],
                     (238, 244, 250))

    DARK = (16, 68, 52)
    MID = (24, 88, 66)
    pine(330, 640, 170, 62, (20, 76, 58))
    pine(720, 640, 190, 66, (20, 76, 58))
    pine(60, 660, 300, 95, DARK)
    pine(985, 660, 330, 100, DARK)
    pine(905, 650, 210, 70, MID)
    pine(140, 655, 200, 64, MID)

    # ---- soft shadows under the actors ----
    ellipse(310, 918, 270, 26, (186, 200, 222))
    ellipse(800, 800, 180, 16, (186, 200, 222))
    ellipse(620, 812, 70, 12, (186, 200, 222))

    # ---- sleigh, fully visible at the right ----
    curve([(668, 792), (780, 796), (900, 792), (948, 770), (956, 736)],
          9, (176, 138, 44))
    curve([(700, 792), (700, 756)], 8, (176, 138, 44))
    curve([(830, 794), (830, 758)], 8, (176, 138, 44))
    poly([(668, 700), (676, 656), (716, 640), (896, 640), (946, 658),
          (958, 696), (940, 742), (716, 752), (676, 742)], (193, 39, 45))
    ellipse(810, 742, 150, 16, (160, 28, 34))
    curve([(676, 656), (716, 640), (896, 640), (946, 658)], 5,
          (232, 196, 90))
    circle(956, 652, 22, (232, 196, 90))
    circle(956, 652, 15, (193, 39, 45))
    # small lantern hanging under the front scroll, warm halo + lit flakes
    seg(956, 674, 956, 686, 4, (60, 40, 20))
    circle(956, 700, 34, (232, 160, 70))
    circle(956, 700, 22, (246, 190, 90))
    circle(956, 700, 15, (252, 214, 120))
    rect(949, 694, 14, 20, (70, 48, 24))
    rect(951, 696, 10, 16, (255, 226, 130))
    circle(928, 676, 2, (255, 240, 200))
    circle(984, 724, 2, (255, 240, 200))
    # gift sack and wrapped presents
    ellipse(770, 664, 48, 32, (122, 84, 52))
    poly([(758, 640), (770, 620), (784, 640)], (104, 70, 42))
    circle(770, 620, 6, (104, 70, 42))
    rect(838, 612, 52, 40, (38, 130, 74))
    rect(861, 612, 6, 40, (232, 196, 90))
    rect(838, 629, 52, 6, (232, 196, 90))
    rect(900, 618, 44, 34, (120, 62, 150))
    rect(919, 618, 6, 34, (232, 196, 90))
    rect(900, 632, 44, 6, (232, 196, 90))

    # ---- Santa on open snow between reindeer and sleigh, hands on hips ----
    rect(586, 742, 20, 52, (178, 32, 38))
    rect(616, 742, 20, 52, (178, 32, 38))
    ellipse(592, 796, 16, 9, (30, 26, 24))
    ellipse(626, 796, 16, 9, (30, 26, 24))
    poly([(576, 742), (586, 668), (636, 668), (646, 742)], (198, 36, 42))
    ellipse(611, 742, 36, 10, (240, 240, 235))
    rect(580, 712, 62, 14, (24, 20, 20))
    rect(604, 711, 16, 16, (232, 196, 90))
    rect(608, 715, 8, 8, (24, 20, 20))
    seg(588, 682, 568, 716, 13, (198, 36, 42))
    seg(568, 716, 586, 730, 13, (198, 36, 42))
    seg(634, 682, 654, 716, 13, (198, 36, 42))
    seg(654, 716, 636, 730, 13, (198, 36, 42))
    circle(586, 730, 8, (244, 205, 170))
    circle(636, 730, 8, (244, 205, 170))
    circle(611, 640, 26, (244, 205, 170))
    ellipse(611, 656, 26, 20, (245, 245, 240))
    circle(603, 636, 3, (30, 26, 24))
    circle(619, 636, 3, (30, 26, 24))
    seg(598, 628, 608, 630, 3, (30, 26, 24))
    seg(614, 630, 624, 628, 3, (30, 26, 24))
    poly([(586, 626), (600, 592), (632, 588), (636, 622)], (198, 36, 42))
    circle(598, 590, 9, (245, 245, 240))
    ellipse(611, 624, 27, 7, (245, 245, 240))

    # ---- reindeer curled up asleep, left foreground ----
    # folded forelegs the head rests on
    ellipse(150, 884, 86, 24, (122, 82, 46))
    ellipse(82, 890, 22, 14, (58, 40, 26))
    ellipse(218, 890, 22, 14, (58, 40, 26))
    # body, belly, haunch, folded hind leg
    ellipse(300, 792, 205, 96, (138, 90, 51))
    ellipse(300, 822, 170, 60, (185, 138, 90))
    ellipse(465, 782, 92, 86, (126, 80, 44))
    ellipse(480, 862, 64, 30, (122, 82, 46))
    ellipse(532, 876, 20, 13, (58, 40, 26))
    # neck and head
    ellipse(148, 762, 72, 56, (138, 90, 51))
    ellipse(118, 802, 84, 60, (138, 90, 51))
    ellipse(70, 822, 46, 32, (217, 180, 138))  # muzzle
    ellipse(150, 752, 18, 10, (122, 82, 46))   # ear
    # branching antlers
    seg(140, 748, 88, 648, 12, (107, 68, 35))
    seg(88, 648, 60, 682, 9, (107, 68, 35))
    seg(88, 648, 114, 676, 9, (107, 68, 35))
    seg(88, 648, 80, 618, 8, (107, 68, 35))
    seg(172, 744, 194, 644, 12, (107, 68, 35))
    seg(194, 644, 166, 672, 9, (107, 68, 35))
    seg(194, 644, 220, 668, 9, (107, 68, 35))
    # red nightcap flopped over one eye
    poly([(94, 762), (120, 712), (172, 700), (202, 720), (190, 756),
          (138, 772)], (198, 36, 42))
    ellipse(140, 766, 50, 9, (245, 245, 240))
    circle(200, 718, 10, (245, 245, 240))
    # closed eye with lashes
    curve([(96, 796), (112, 802), (128, 796)], 4, (40, 28, 20))
    seg(100, 800, 96, 810, 3, (40, 28, 20))
    seg(112, 802, 110, 812, 3, (40, 28, 20))
    seg(124, 800, 126, 809, 3, (40, 28, 20))
    # glowing red nose, fully on canvas
    circle(36, 812, 26, (240, 120, 100))
    circle(36, 812, 17, (227, 48, 48))
    circle(30, 806, 6, (255, 120, 110))
    # faint breath puff in the cold air
    circle(52, 796, 9, (226, 235, 246))
    circle(66, 786, 6, (226, 235, 246))
    # half-eaten carrot dropped by the muzzle
    poly([(40, 912), (90, 904), (86, 920), (40, 924)], (232, 120, 40))
    poly([(40, 912), (26, 900), (34, 916)], (74, 140, 60))
    circle(86, 912, 7, (226, 235, 246))  # the bite taken out
    # harness strap still ON across the back, gold buckle
    curve([(266, 700), (282, 790), (292, 884)], 15, (122, 31, 36))
    rect(270, 780, 18, 14, (232, 196, 90))
    # slipped strap lying loose on the snow, gold buckle glinting
    curve([(222, 922), (300, 938), (390, 930)], 13, (122, 31, 36))
    rect(292, 926, 18, 13, (232, 196, 90))
    # slack reins drooping down onto the snow near Santa's feet
    curve([(188, 838), (250, 916), (370, 934), (470, 892), (560, 826)],
          6, (90, 58, 34))


def png_bytes():
    raw = b''.join(b'\x00' + bytes(img[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(t, data):
        c = struct.pack('>I', len(data)) + t + data
        return c + struct.pack('>I', zlib.crc32(t + data) & 0xffffffff)

    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 6))
            + chunk(b'IEND', b''))


def main():
    draw()
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '.')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'entry.png')
    data = png_bytes()
    with open(path, 'wb') as f:
        f.write(data)
    print('wrote %s (%d bytes, 1024x1024)' % (path, len(data)))


if __name__ == '__main__':
    main()
