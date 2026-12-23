#!/usr/bin/env python3
"""Totally Innocent: a calm cat, a toppled mug, and a trail of coffee paw
prints that absolutely proves nothing.

Pure Python stdlib. Procedurally draws one 1024x1024 PNG (rendered at 2x and
box-downscaled for antialiasing) and writes it to /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2
W = 1024 * S
H = 1024 * S

INK = (52, 36, 34)
WALL_T = (250, 226, 190)
WALL_B = (238, 196, 152)
TABLE = (166, 104, 62)
TABLE_D = (128, 76, 44)
TABLE_L = (196, 134, 84)
WOOD_LINE = (140, 86, 50)
CURTAIN = (214, 92, 84)
CURTAIN_D = (178, 66, 62)
SKY = (168, 216, 240)
SKY_L = (214, 240, 250)
SUN = (255, 214, 96)
LEAF = (84, 160, 92)
LEAF_D = (56, 128, 70)
FUR = (244, 158, 74)
FUR_D = (214, 116, 44)
FUR_L = (252, 190, 118)
CREAM = (255, 244, 224)
PINK = (248, 150, 158)
BLUSH = (250, 168, 146)
MUG = (216, 56, 56)
MUG_D = (170, 36, 42)
MUG_L = (240, 96, 88)
COFFEE = (92, 52, 30)
COFFEE_L = (128, 78, 44)
WHITE = (255, 252, 246)
GREY = (150, 148, 156)
GOLD = (252, 200, 64)
TEAL = (64, 150, 150)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x0, x1, color, alpha=255):
        yi = int(round(y * S))
        if yi < 0 or yi >= H:
            return
        lo = max(int(round(min(x0, x1) * S)), 0)
        hi = min(int(round(max(x0, x1) * S)), W - 1)
        if hi < lo:
            return
        base = (yi * W + lo) * 3
        n = hi - lo + 1
        if alpha >= 255:
            self.buf[base:base + n * 3] = bytes(color) * n
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = color
            buf = self.buf
            for i in range(base, base + n * 3, 3):
                buf[i] = int(buf[i] * ia + r * a)
                buf[i + 1] = int(buf[i + 1] * ia + g * a)
                buf[i + 2] = int(buf[i + 2] * ia + b * a)

    def gradient(self, top, bottom):
        for yi in range(H):
            t = yi / (H - 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            base = yi * W * 3
            self.buf[base:base + W * 3] = bytes(c) * W

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for yi in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            y = yi / S
            dy = (y - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(y, cx - dx, cx + dx, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        y = y0
        while y <= y1:
            self.span(y, x0, x1, color, alpha)
            y += 1.0 / S

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        n = len(pts)
        for yi in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yi / S
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color, alpha)

    def line(self, p, q, width, color, alpha=255):
        dist = math.hypot(q[0] - p[0], q[1] - p[1])
        steps = max(1, int(dist / max(1.0, width * 0.22)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p[0] + (q[0] - p[0]) * t,
                        p[1] + (q[1] - p[1]) * t, width / 2, color, alpha)

    def path(self, pts, width, color, alpha=255):
        for i in range(len(pts) - 1):
            self.line(pts[i], pts[i + 1], width, color, alpha)

    def bezier(self, p0, p1, p2, p3, width, color, alpha=255, n=42):
        pts = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0]
                        + 3 * u * t * t * p2[0] + t**3 * p3[0],
                        u**3 * p0[1] + 3 * u * u * t * p1[1]
                        + 3 * u * t * t * p2[1] + t**3 * p3[1]))
        self.path(pts, width, color, alpha)
        return pts

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=255, n=56):
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
                cy + ry * math.sin(a0 + (a1 - a0) * i / n))
               for i in range(n + 1)]
        self.path(pts, width, color, alpha)


def outline_ellipse(cv, cx, cy, rx, ry, color=INK, w=7):
    cv.ellipse(cx, cy, rx + w / 2, ry + w / 2, color)
    return (cx, cy, rx - w / 2, ry - w / 2)


def paw_print(cv, x, y, s, color, alpha=200):
    cv.ellipse(x, y, 16 * s, 12 * s, color, alpha)
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        cv.ellipse(x + dx * s, y + dy * s, 6.5 * s, 8.5 * s, color, alpha)


def draw_room(cv):
    cv.gradient(WALL_T, WALL_B)
    # sunbeams from the window
    cv.poly([(90, 90), (430, 90), (760, 700), (300, 700)], SUN, 42)
    cv.poly([(430, 90), (520, 90), (900, 700), (760, 700)], SUN, 30)
    # window, top left
    cv.rrect(64, 56, 452, 452, 18, INK)
    cv.rrect(80, 72, 436, 436, 12, SKY)
    cv.circle(356, 150, 52, SUN)
    cv.circle(356, 150, 66, SUN, 70)
    for cx, cy, r in ((150, 150, 44), (205, 138, 54), (262, 152, 40),
                       (140, 330, 36), (190, 320, 44)):
        cv.ellipse(cx, cy, r, r * 0.52, WHITE, 225)
    cv.poly([(80, 436), (210, 300), (330, 436)], LEAF)
    cv.poly([(230, 436), (360, 322), (436, 436)], LEAF_D)
    cv.rect(248, 72, 268, 436, WHITE)
    cv.rect(80, 244, 436, 264, WHITE)
    cv.rrect(64, 56, 452, 452, 18, INK, 0)
    cv.rect(48, 436, 468, 462, TABLE_D)
    # curtains
    for x0, flip in ((52, 1), (398, -1)):
        pts = [(x0, 44), (x0 + 74 * flip, 44), (x0 + 40 * flip, 250),
               (x0 + 66 * flip, 470), (x0, 470)]
        cv.poly(pts, CURTAIN)
        for i in range(3):
            cv.line((x0 + (16 + i * 18) * flip, 60),
                    (x0 + (10 + i * 16) * flip, 450), 7, CURTAIN_D)
    cv.rect(40, 34, 476, 50, INK)
    # shelf with jars, top right
    cv.rect(610, 300, 972, 322, TABLE_D)
    cv.rect(610, 322, 972, 334, TABLE)
    for x, w, h, c in ((640, 66, 96, TEAL), (724, 54, 76, MUG),
                       (796, 72, 110, GOLD), (886, 60, 84, LEAF)):
        cv.rrect(x, 300 - h, x + w, 300, 10, c)
        cv.rect(x + 6, 300 - h - 16, x + w - 6, 300 - h + 4, INK)
        cv.ellipse(x + w / 2, 300 - h / 2, w * 0.26, h * 0.24, WHITE, 110)
    # hanging plant
    cv.line((880, 0), (880, 108), 5, INK)
    cv.poly([(838, 108), (922, 108), (904, 176), (856, 176)], CURTAIN)
    for dx, dy, r in ((-46, 96, 30), (0, 76, 36), (46, 96, 30),
                      (-62, 140, 24), (62, 140, 24), (-30, 196, 20),
                      (34, 204, 20)):
        cv.ellipse(880 + dx, dy, r, r * 0.62, LEAF if dx % 2 else LEAF_D)
    # picture frame: a very innocent fish
    cv.rrect(536, 70, 700, 208, 10, TABLE_D)
    cv.rrect(550, 84, 686, 194, 6, SKY_L)
    cv.ellipse(612, 140, 46, 27, TEAL)
    cv.poly([(654, 140), (680, 117), (680, 163)], TEAL)
    cv.circle(590, 133, 6, INK)
    cv.arc(576, 146, 11, 8, -0.6, 1.2, 5, INK)
    # table
    cv.rect(0, 690, 1024, 1024, TABLE)
    cv.rect(0, 690, 1024, 716, TABLE_L)
    for y in (770, 856, 942):
        cv.line((0, y), (1024, y), 5, WOOD_LINE, 150)
    for x, y in ((140, 812), (520, 900), (880, 800), (300, 972), (740, 966)):
        cv.arc(x, y, 46, 12, 0.15, math.pi - 0.15, 4, WOOD_LINE, 130)
    # woven placemat under the scene
    cv.ellipse(512, 884, 452, 118, (238, 214, 168))
    cv.ellipse(512, 884, 452, 118, (238, 214, 168))
    for r in (420, 372, 324):
        cv.arc(512, 884, r, r * 0.26, 0, math.tau, 5, CURTAIN, 120, n=90)


def draw_cat(cv):
    cx = 372
    # soft shadow
    cv.ellipse(cx, 918, 236, 44, INK, 60)
    # tail curled neatly around the front: nothing to see here
    cv.bezier((cx + 168, 866), (cx + 300, 880), (cx + 268, 952),
              (cx + 96, 950), 56, FUR)
    cv.bezier((cx + 168, 866), (cx + 300, 880), (cx + 268, 952),
              (cx + 96, 950), 56, FUR_D, 0)
    for t in (0.55, 0.72, 0.88):
        x = cx + 250 - t * 150
        cv.line((x, 902 + t * 34), (x + 8, 946 + t * 6), 13, FUR_D)
    cv.ellipse(cx + 92, 946, 30, 18, CREAM)
    # body
    cv.ellipse(cx, 742, 196, 196, INK)
    cv.ellipse(cx, 738, 188, 188, FUR)
    cv.ellipse(cx - 58, 700, 108, 150, FUR_L, 120)
    # chest bib
    cv.ellipse(cx, 770, 104, 142, CREAM)
    # haunches
    cv.ellipse(cx - 158, 856, 82, 74, FUR)
    cv.ellipse(cx + 158, 856, 82, 74, FUR)
    cv.arc(cx - 158, 856, 82, 74, 0.4, 2.6, 6, FUR_D)
    cv.arc(cx + 158, 856, 82, 74, 0.5, 2.7, 6, FUR_D)
    # front legs, paws placed with exaggerated neatness
    for dx in (-62, 62):
        cv.rrect(cx + dx - 34, 760, cx + dx + 34, 918, 30, FUR)
        cv.ellipse(cx + dx, 918, 46, 26, CREAM)
        for toe in (-16, 0, 16):
            cv.line((cx + dx + toe, 904), (cx + dx + toe, 928), 5, FUR_D)
    # one paw has a faint coffee stain. Coincidence.
    cv.ellipse(cx + 76, 912, 20, 13, COFFEE_L, 170)
    # body stripes
    for dx, y in ((-150, 672), (150, 672)):
        cv.arc(cx + dx, y, 26, 44, -0.9, 0.9, 12, FUR_D)
    # ears
    for sgn in (-1, 1):
        cv.poly([(cx + sgn * 128, 408), (cx + sgn * 176, 238),
                 (cx + sgn * 38, 322)], INK)
        cv.poly([(cx + sgn * 122, 400), (cx + sgn * 164, 258),
                 (cx + sgn * 46, 326)], FUR)
        cv.poly([(cx + sgn * 116, 382), (cx + sgn * 146, 290),
                 (cx + sgn * 66, 334)], PINK)
    # head
    cv.ellipse(cx, 452, 188, 168, INK)
    cv.ellipse(cx, 448, 180, 160, FUR)
    cv.ellipse(cx - 66, 398, 96, 92, FUR_L, 110)
    # forehead stripes
    for dx, ln in ((-58, 52), (0, 64), (58, 52)):
        cv.line((cx + dx, 300), (cx + dx * 0.82, 300 + ln), 14, FUR_D)
    for sgn in (-1, 1):
        cv.line((cx + sgn * 150, 420), (cx + sgn * 108, 438), 12, FUR_D)
        cv.line((cx + sgn * 154, 472), (cx + sgn * 112, 478), 12, FUR_D)
    # muzzle
    cv.ellipse(cx, 540, 104, 70, CREAM)
    # THE EYES: huge, round, devastatingly innocent, glancing away
    for sgn in (-1, 1):
        ex = cx + sgn * 76
        cv.ellipse(ex, 448, 47, 56, INK)
        cv.ellipse(ex, 448, 42, 51, WHITE)
        cv.ellipse(ex + 13, 452, 27, 38, (64, 140, 84))
        cv.ellipse(ex + 15, 454, 15, 27, INK)
        cv.circle(ex + 6, 434, 11, WHITE)
        cv.circle(ex + 24, 472, 6, WHITE)
        # raised brows of pure surprise
        cv.arc(ex, 372, 44, 26, math.pi * 1.12, math.pi * 1.88, 9, FUR_D)
    # nose and tiny flat mouth
    cv.poly([(cx - 17, 522), (cx + 17, 522), (cx, 542)], PINK)
    cv.line((cx, 542), (cx, 556), 6, INK)
    cv.arc(cx - 20, 552, 20, 13, 0.15, math.pi * 0.85, 6, INK)
    cv.arc(cx + 20, 552, 20, 13, math.pi * 0.15, math.pi * 0.85, 6, INK)
    # blush
    cv.ellipse(cx - 128, 528, 34, 20, BLUSH, 150)
    cv.ellipse(cx + 128, 528, 34, 20, BLUSH, 150)
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -26), (0, 0), (16, 26)):
            cv.line((cx + sgn * 66, 532 + dy),
                    (cx + sgn * 196, 532 + dy + tilt), 5, WHITE, 220)
    # a small halo, tilted. It has clearly just been put on.
    cv.arc(cx + 6, 238, 74, 22, 0, math.tau, 13, GOLD, n=72)
    cv.arc(cx + 6, 238, 74, 22, math.pi * 0.9, math.pi * 1.5, 13,
           (255, 232, 150), n=24)
    for dx, dy in ((-96, 214), (104, 206), (70, 262)):
        cv.line((cx + dx - 12, dy), (cx + dx + 12, dy), 6, GOLD)
        cv.line((cx + dx, dy - 12), (cx + dx, dy + 12), 6, GOLD)


def draw_mug_and_spill(cv):
    # the spill: a glossy coffee lake with drips and splashes
    cv.ellipse(782, 906, 218, 62, COFFEE)
    cv.ellipse(700, 884, 150, 44, COFFEE)
    cv.ellipse(884, 880, 110, 36, COFFEE)
    cv.ellipse(640, 928, 96, 30, COFFEE)
    cv.ellipse(782, 896, 168, 40, COFFEE_L, 130)
    for x, y, r in ((566, 884, 15), (596, 946, 11), (962, 938, 14),
                    (1000, 886, 9), (724, 966, 10), (884, 962, 12),
                    (540, 922, 8)):
        cv.ellipse(x, y, r, r * 0.55, COFFEE)
    # glossy highlights on the lake
    cv.arc(742, 892, 92, 24, math.pi * 1.05, math.pi * 1.55, 9, WHITE, 120)
    cv.arc(856, 916, 56, 15, math.pi * 1.1, math.pi * 1.6, 7, WHITE, 100)
    # paw prints walking away from the scene of the crime
    paw_print(cv, 618, 958, 0.95, COFFEE, 220)
    paw_print(cv, 556, 982, 0.9, COFFEE, 195)
    paw_print(cv, 500, 952, 0.85, COFFEE, 165)
    # the toppled mug, lying on its side, mouth toward the spill
    cv.ellipse(806, 846, 128, 34, INK, 55)          # shadow
    # handle, sticking up in surrender
    cv.arc(898, 756, 58, 66, -1.9, 1.5, 30, INK)
    cv.arc(898, 756, 58, 66, -1.9, 1.5, 19, MUG)
    # body: a lying cylinder
    cv.poly([(690, 726), (884, 700), (896, 842), (702, 866)], INK)
    cv.poly([(698, 734), (878, 708), (889, 836), (708, 858)], MUG)
    cv.poly([(698, 734), (878, 708), (882, 756), (702, 782)], MUG_L)
    # white stripe + heart on the mug
    cv.poly([(742, 730), (782, 726), (788, 848), (748, 852)], WHITE)
    hx, hy = 822, 778
    cv.circle(hx - 17, hy - 8, 19, WHITE)
    cv.circle(hx + 17, hy - 8, 19, WHITE)
    cv.poly([(hx - 34, hy), (hx + 34, hy), (hx, hy + 44)], WHITE)
    # open mouth of the mug (ellipse facing viewer-left)
    cv.ellipse(700, 796, 40, 72, INK)
    cv.ellipse(700, 796, 33, 65, MUG_D)
    cv.ellipse(700, 796, 26, 57, COFFEE)
    cv.ellipse(692, 768, 12, 26, COFFEE_L, 160)
    # last drips falling from the rim
    for x, y in ((664, 838), (652, 868), (676, 884)):
        cv.ellipse(x, y, 8, 13, COFFEE)
    # steam still rising, because this JUST happened
    for x, ph in ((726, 0), (786, 2.1), (846, 4.2)):
        pts = [(x + 20 * math.sin(ph + t * 2.4), 692 - t * 128)
               for t in [i / 24 for i in range(25)]]
        cv.path(pts, 9, WHITE, 105)
    # escaped spoon
    cv.line((600, 966), (716, 930), 13, GREY)
    cv.ellipse(736, 924, 34, 17, GREY)
    cv.ellipse(736, 922, 24, 11, (196, 196, 204))
    # one coffee droplet on the cat-facing rim of the placemat
    cv.ellipse(520, 902, 13, 7, COFFEE, 180)
    # sugar cubes, scattered in panic
    for x, y, a in ((560, 820, 0.4), (946, 822, -0.3), (980, 856, 0.2)):
        pts = [(x + 26 * math.cos(a + k * math.pi / 2 + 0.78),
                y + 20 * math.sin(a + k * math.pi / 2 + 0.78))
               for k in range(4)]
        cv.poly(pts, WHITE)
        cv.poly([(p[0], p[1] - 12) for p in pts], (240, 240, 236), 160)


def render():
    cv = Canvas()
    draw_room(cv)
    draw_mug_and_spill(cv)
    draw_cat(cv)
    # gentle vignette
    for i in range(12):
        cv.arc(512, 512, 726 - i * 4, 726 - i * 4, 0, math.tau, 5,
               (70, 40, 30), 6, n=90)
    return cv


def write_png(cv, path):
    n = 1024
    raw = bytearray()
    buf = cv.buf
    for y in range(n):
        raw.append(0)
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        for x in range(n):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    cv = render()
    try:
        os.makedirs("/output", exist_ok=True)
        write_png(cv, "/output/entry.png")
    except OSError:
        write_png(cv, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "entry.png"))


if __name__ == "__main__":
    main()
