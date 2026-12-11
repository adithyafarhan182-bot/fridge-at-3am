#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one PNG, drawn with the standard library only.

Story in one frame: the egg, in a nightcap and slippers, tiptoes off
with a stolen slice of cake, finger to its lips, while the milk carton
on guard duty sleeps standing up. The clock on the back wall says 3.
No text anywhere: the food tells the joke.

Everything is rasterised by hand (scanline shapes on a 2x supersampled
buffer, box-downscaled, PNG-encoded with zlib) so the entry needs no
third-party packages at all.
"""
import math
import os
import struct
import sys
import zlib

SS = 2                 # supersampling factor
SIZE = 1024            # final image is SIZE x SIZE
W = SIZE * SS          # working buffer edge

# palette -----------------------------------------------------------------
INK = (38, 32, 54)         # outlines / pupils
NIGHT_TOP = (10, 14, 38)
NIGHT_BOT = (30, 44, 78)
WALL = (52, 72, 108)
WALL_DARK = (36, 52, 84)
SHELF = (150, 190, 220)
SHELF_EDGE = (210, 235, 250)
GLOW = (255, 214, 130)
CREAM = (255, 248, 232)
EGG_SHELL = (255, 250, 240)
YOLK = (255, 176, 32)
YOLK_DARK = (240, 140, 20)
CAP_BLUE = (70, 110, 220)
CAP_DARK = (48, 80, 180)
SLIPPER = (240, 90, 120)
CAKE_PINK = (248, 130, 170)
CAKE_DEEP = (232, 92, 140)
CAKE_CREAM = (255, 236, 210)
CHOCO = (110, 64, 44)
CHERRY = (220, 40, 70)
MILK_BODY = (245, 248, 252)
MILK_BLUE = (64, 120, 210)
MILK_DARK = (44, 88, 170)
GOLD = (255, 196, 64)
CARROT = (245, 130, 40)
LEAF = (70, 180, 90)
CHEESE = (255, 200, 70)
CHEESE_DARK = (235, 165, 40)
PICKLE = (90, 170, 80)
JAR_RED = (200, 70, 80)
JAR_GREEN = (80, 160, 110)
JAR_PURPLE = (140, 100, 190)
BLUSH = (255, 160, 170)
STEEL = (190, 200, 215)

_BLEND_CACHE = {}


class Canvas:
    """Tiny scanline rasteriser on an RGB bytearray, coords in 1024-space."""

    def __init__(self):
        self.px = bytearray(W * W * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        row = y * W * 3
        if alpha >= 255:
            self.px[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            # per-channel lookup tables + bytes.translate: C-speed blending
            key = (color, alpha)
            tables = _BLEND_CACHE.get(key)
            if tables is None:
                inv = 255 - alpha
                tables = tuple(
                    bytes((c * alpha + v * inv) // 255 for v in range(256))
                    for c in color)
                _BLEND_CACHE[key] = tables
            start, end = row + x0 * 3, row + (x1 + 1) * 3
            seg = bytearray(self.px[start:end])
            for ch in range(3):
                seg[ch::3] = bytes(seg[ch::3]).translate(tables[ch])
            self.px[start:end] = seg

    def gradient(self, top, bottom):
        for y in range(W):
            t = y / (W - 1)
            c = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self._span(y, 0, W - 1, c)

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(round(y * SS), round((y + h) * SS)):
            self._span(yy, round(x * SS), round((x + w) * SS) - 1, color, alpha)

    def rrect(self, x, y, w, h, rad, color, alpha=255):
        rad = min(rad, w / 2, h / 2)
        for yy in range(round(y * SS), round((y + h) * SS)):
            cy = yy / SS
            if cy < y + rad:
                dy = (y + rad) - cy
            elif cy > y + h - rad:
                dy = cy - (y + h - rad)
            else:
                dy = 0.0
            inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy)) if dy else 0.0
            self._span(yy, round((x + inset) * SS),
                       round((x + w - inset) * SS) - 1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for yy in range(round((cy - ry) * SS), round((cy + ry) * SS) + 1):
            t = (yy / SS - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, round((cx - dx) * SS), round((cx + dx) * SS), color, alpha)

    def ring(self, cx, cy, rx, ry, thick, color, alpha=255):
        irx, iry = rx - thick, ry - thick
        for yy in range(round((cy - ry) * SS), round((cy + ry) * SS) + 1):
            t = (yy / SS - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            ti = (yy / SS - cy) / iry if iry > 0 else 2
            if abs(ti) < 1:
                dxi = irx * math.sqrt(1 - ti * ti)
                self._span(yy, round((cx - dx) * SS), round((cx - dxi) * SS), color, alpha)
                self._span(yy, round((cx + dxi) * SS), round((cx + dx) * SS), color, alpha)
            else:
                self._span(yy, round((cx - dx) * SS), round((cx + dx) * SS), color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(round(min(ys) * SS), round(max(ys) * SS) + 1):
            cy = yy / SS
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= cy < y2) or (y2 <= cy < y1):
                    xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, round(xs[i] * SS), round(xs[i + 1] * SS), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=255):
        # capsule, one span per row: union of the two end circles and the
        # strip between them (the capsule is convex, so one interval)
        r = width / 2
        vx, vy = x2 - x1, y2 - y1
        length = math.hypot(vx, vy) or 1.0
        for yy in range(round((min(y1, y2) - r) * SS),
                        round((max(y1, y2) + r) * SS) + 1):
            cy = yy / SS
            lo, hi = None, None

            def grow(a, b):
                nonlocal lo, hi
                lo = a if lo is None else min(lo, a)
                hi = b if hi is None else max(hi, b)

            for ex, ey in ((x1, y1), (x2, y2)):
                dy = cy - ey
                if abs(dy) <= r:
                    dx = math.sqrt(r * r - dy * dy)
                    grow(ex - dx, ex + dx)
            # strip: |(x-x1)*vy - (cy-y1)*vx| <= r*length and the
            # projection of (x, cy) onto the segment stays within [0, 1]
            bounds = []
            ok = True
            for coef, const, limit in (
                    (vy, -(cy - y1) * vx, r * length),
                    (vx, (cy - y1) * vy, None)):
                if abs(coef) < 1e-9:
                    if limit is not None and abs(const) > limit:
                        ok = False
                    if limit is None and not 0 <= const <= length * length:
                        ok = False
                    continue
                if limit is not None:
                    a = x1 + (-limit - const) / coef
                    b = x1 + (limit - const) / coef
                else:
                    a = x1 + (0 - const) / coef
                    b = x1 + (length * length - const) / coef
                bounds.append((min(a, b), max(a, b)))
            if ok and bounds:
                a = max(b[0] for b in bounds)
                b = min(b[1] for b in bounds)
                if a <= b:
                    grow(a, b)
            if lo is not None:
                self._span(yy, round(lo * SS), round(hi * SS), color, alpha)

    def arc(self, cx, cy, r, a1, a2, width, color, alpha=255):
        steps = max(8, int(abs(a2 - a1) * r / 6))
        prev = None
        for i in range(steps + 1):
            a = a1 + (a2 - a1) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def star(self, cx, cy, r, color, alpha=255):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.poly(pts, color, alpha)


def eyes(cv, cx, cy, gap, look_x=0, look_y=0, r=17, sleepy=False):
    """A pair of cartoon eyes; sleepy draws closed curved lids instead."""
    for s in (-1, 1):
        ex = cx + s * gap
        if sleepy:
            cv.arc(ex, cy - 4, r * 0.95, math.pi * 0.15, math.pi * 0.85, 7, INK)
        else:
            cv.ellipse(ex, cy, r, r * 1.25, (255, 255, 255))
            cv.ellipse(ex + look_x, cy + look_y, r * 0.48, r * 0.58, INK)
            cv.ellipse(ex + look_x - 3, cy + look_y - 5, 3.5, 4.5, (255, 255, 255))


def smile(cv, cx, cy, r, width=7, flip=False):
    if flip:
        cv.arc(cx, cy + r * 0.55, r, math.pi * 1.18, math.pi * 1.82, width, INK)
    else:
        cv.arc(cx, cy - r * 0.35, r, math.pi * 0.18, math.pi * 0.82, width, INK)


def jar(cv, cx, base, w, h, body, lid, sleepy=True, look_x=0):
    cv.rrect(cx - w / 2 - 4, base - h - 4, w + 8, h + 8, 22, INK)
    cv.rrect(cx - w / 2, base - h, w, h, 20, body)
    cv.rrect(cx - w / 2 + 10, base - h + 34, w - 20, h - 62, 14, CREAM, 70)
    cv.rrect(cx - w / 2 - 6, base - h - 26, w + 12, 30, 10, lid)
    eyes(cv, cx, base - h / 2 - 6, w * 0.22, look_x=look_x, r=13, sleepy=sleepy)
    if sleepy:
        cv.ellipse(cx, base - h / 2 + 26, 9, 11, INK)
    else:
        smile(cv, cx, base - h / 2 + 22, 15, 6)


def draw_scene(cv):
    cv.gradient(NIGHT_TOP, NIGHT_BOT)
    # fridge interior: back wall, side shading, door frame
    cv.rrect(30, 24, 964, 976, 46, INK)
    cv.rrect(44, 38, 936, 948, 38, WALL)
    cv.poly([(44, 38), (150, 120), (150, 900), (44, 986)], WALL_DARK, 120)
    cv.poly([(980, 38), (874, 120), (874, 900), (980, 986)], WALL_DARK, 120)
    cv.rect(150, 120, 724, 780, (64, 88, 128))

    # lamp glow + light cone from the top of the fridge
    for i in range(26, 0, -1):
        cv.ellipse(512, 440, 19 * i, 17 * i, GLOW, 7)
    cv.poly([(452, 96), (572, 96), (880, 850), (150, 850)], GLOW, 34)
    cv.rrect(452, 58, 120, 30, 12, STEEL)
    cv.ellipse(512, 96, 52, 20, (255, 240, 190))
    cv.ellipse(512, 96, 30, 12, (255, 255, 235))

    # wall clock: hands on 3:00 sharp
    cv.ellipse(845, 168, 80, 80, INK)
    cv.ellipse(845, 168, 72, 72, CREAM)
    for i in range(12):
        a = i * math.pi / 6
        cv.ellipse(845 + 58 * math.sin(a), 168 - 58 * math.cos(a), 5, 5, INK)
    cv.line(845, 168, 845, 118, 11, INK)          # minute hand up
    cv.line(845, 168, 888, 168, 13, INK)          # hour hand on the 3
    cv.ellipse(845, 168, 10, 10, CHERRY)

    # top shelf with sleepy jars and one wide-awake cheese witness
    jar(cv, 215, 292, 104, 150, JAR_RED, GOLD, sleepy=True)
    jar(cv, 360, 292, 96, 132, JAR_GREEN, STEEL, sleepy=False, look_x=6)
    jar(cv, 500, 292, 88, 118, JAR_PURPLE, GOLD, sleepy=True)
    # cheese wedge, pointing down at the thief
    cv.poly([(590, 292), (722, 292), (722, 168)], INK)
    cv.poly([(600, 286), (714, 286), (714, 180)], CHEESE)
    for hx, hy, hr in ((688, 268, 14), (702, 224, 10), (640, 280, 9)):
        cv.ellipse(hx, hy, hr, hr, CHEESE_DARK)
    eyes(cv, 676, 238, 20, look_x=-5, look_y=5, r=12)
    cv.ellipse(676, 266, 10, 13, INK)             # shocked little mouth
    cv.line(618, 278, 558, 338, 17, INK)
    cv.line(618, 278, 558, 338, 11, CHEESE)       # pointing arm
    cv.ellipse(554, 342, 13, 13, CHEESE)
    # shelf bar
    cv.rrect(86, 292, 852, 18, 8, SHELF)
    cv.rect(86, 292, 852, 6, SHELF_EDGE)

    # crisper drawer under the main shelf
    cv.rrect(120, 872, 784, 96, 18, (44, 64, 98))
    cv.rrect(430, 888, 164, 14, 7, SHELF)
    for vx, vc in ((230, LEAF), (320, CARROT), (700, JAR_RED), (790, LEAF)):
        cv.ellipse(vx, 938, 42, 24, vc, 90)

    # floor shadows + tiptoe footprints sneaking rightwards
    cv.ellipse(160, 852, 105, 20, INK, 90)
    cv.ellipse(415, 856, 150, 22, INK, 90)
    cv.ellipse(805, 852, 185, 24, INK, 90)
    for i, fx in enumerate(range(268, 640, 62)):
        cv.ellipse(fx, 868 + (14 if i % 2 else -4), 17, 8, CREAM, 110)

    draw_milk_guard(cv)
    draw_cake(cv)
    draw_egg_thief(cv)

    # warm centre glow, dark corners, a few sparkles in the cold air
    for i in range(22, 0, -1):
        cv.ellipse(512, 540, 20 * i, 18 * i, GLOW, 5)
    for cx, cy in ((30, 30), (994, 30), (30, 994), (994, 994)):
        for i in range(14, 0, -1):
            cv.ellipse(cx, cy, 24 * i, 24 * i, (4, 6, 20), 9)
    for sx, sy, sr in ((300, 380, 13), (760, 420, 11), (620, 330, 9), (120, 780, 10)):
        cv.star(sx, sy, sr, (255, 236, 170), 200)


def draw_milk_guard(cv):
    """Milk carton on guard duty, fast asleep standing up."""
    # carrot spear, held upright
    cv.line(262, 520, 262, 838, 15, CARROT)
    cv.poly([(262, 428), (240, 528), (284, 528)], CARROT)
    cv.line(262, 432, 238, 392, 11, LEAF)
    cv.line(262, 432, 262, 384, 11, LEAF)
    cv.line(262, 432, 288, 394, 11, LEAF)
    # carton body with gabled top
    cv.rrect(72, 464, 162, 380, 16, INK)
    cv.rrect(79, 471, 148, 366, 13, MILK_BODY)
    cv.poly([(72, 478), (153, 396), (234, 478)], INK)
    cv.poly([(82, 474), (153, 406), (224, 474)], MILK_BLUE)
    cv.rrect(126, 382, 54, 26, 8, MILK_DARK)
    # guard cap brim + label band with a gold badge star
    cv.rrect(79, 596, 148, 26, 10, MILK_BLUE)
    cv.rect(79, 660, 148, 96, MILK_BLUE)
    cv.ellipse(153, 708, 40, 40, MILK_DARK)
    cv.star(153, 708, 30, GOLD)
    # sleeping face: closed eyes, open snoring mouth, blush
    eyes(cv, 153, 548, 38, r=16, sleepy=True)
    cv.ellipse(153, 582, 13, 16, INK)
    cv.ellipse(153, 588, 8, 8, (200, 90, 110))
    cv.ellipse(104, 574, 16, 10, BLUSH, 170)
    cv.ellipse(202, 574, 16, 10, BLUSH, 170)
    # arm draped on the spear, shoes
    cv.line(222, 640, 258, 612, 24, INK)
    cv.line(222, 640, 258, 612, 16, MILK_BODY)
    cv.ellipse(262, 610, 15, 15, MILK_BODY)
    cv.ellipse(112, 846, 34, 14, INK)
    cv.ellipse(196, 846, 34, 14, INK)
    # snore bubbles drifting up
    for bx, by, br in ((112, 512, 12), (86, 466, 17), (70, 410, 23)):
        cv.ring(bx, by, br, br, 5, (205, 230, 250), 210)
        cv.ellipse(bx - br * 0.35, by - br * 0.35, 4, 4, (255, 255, 255), 220)


def draw_cake(cv):
    """The cake: one slice already gone, caught mid-shock."""
    cv.ellipse(805, 842, 172, 27, INK)
    cv.ellipse(805, 838, 164, 24, CREAM)
    cv.rrect(669, 604, 272, 238, 20, INK)
    cv.rrect(677, 612, 256, 224, 17, CAKE_PINK)
    cv.rect(677, 690, 256, 24, CAKE_CREAM)
    cv.rect(677, 762, 256, 20, CHOCO)
    # cut face where the slice was taken
    cv.poly([(677, 612), (800, 612), (800, 836), (677, 836)], CAKE_CREAM)
    cv.rect(677, 690, 123, 24, CAKE_PINK)
    cv.rect(677, 762, 123, 20, CHOCO)
    cv.line(800, 612, 800, 836, 7, CAKE_DEEP)
    # frosting top with drips
    cv.ellipse(805, 614, 134, 40, INK)
    cv.ellipse(805, 610, 128, 36, CAKE_DEEP)
    for dx, dl in ((-108, 30), (-66, 46), (-24, 28), (22, 44), (66, 30), (106, 42)):
        cv.rrect(805 + dx - 13, 622, 26, dl, 12, CAKE_DEEP)
    # cherry on top
    cv.arc(818, 556, 26, math.pi * 1.05, math.pi * 1.75, 7, CHOCO)
    cv.ellipse(802, 572, 27, 27, INK)
    cv.ellipse(802, 570, 24, 24, CHERRY)
    cv.ellipse(793, 561, 7, 9, (255, 200, 210))
    # shocked face, staring left at the thief
    cv.arc(838, 682, 20, math.pi * 1.15, math.pi * 1.8, 7, INK)
    cv.arc(896, 682, 20, math.pi * 1.2, math.pi * 1.85, 7, INK)
    eyes(cv, 867, 706, 29, look_x=-7, r=16)
    cv.ellipse(867, 752, 14, 18, INK)
    cv.ellipse(867, 760, 8, 8, (200, 90, 110))
    cv.ellipse(820, 742, 15, 10, BLUSH, 170)
    # crumbs on the plate and floor
    for cx, cy, cr in ((700, 852, 7), (742, 862, 5), (660, 846, 5), (880, 858, 6)):
        cv.ellipse(cx, cy, cr, cr * 0.7, CAKE_DEEP)


def draw_egg_thief(cv):
    """The egg: nightcap, slippers, stolen slice, finger to its lips."""
    # legs: one planted, one raised mid-tiptoe
    cv.line(368, 740, 352, 828, 21, INK)
    cv.line(368, 740, 352, 828, 13, EGG_SHELL)
    cv.line(452, 736, 512, 776, 21, INK)
    cv.line(452, 736, 512, 776, 13, EGG_SHELL)
    cv.ellipse(344, 842, 40, 17, INK)
    cv.ellipse(344, 838, 37, 15, SLIPPER)
    cv.ellipse(330, 830, 12, 10, CREAM)           # slipper pompom
    cv.ellipse(528, 786, 38, 16, INK)
    cv.ellipse(528, 782, 35, 14, SLIPPER)
    cv.ellipse(512, 774, 11, 9, CREAM)
    # body
    cv.ellipse(408, 598, 134, 174, INK)
    cv.ellipse(408, 598, 127, 167, EGG_SHELL)
    cv.ellipse(408, 668, 74, 84, YOLK)
    cv.ellipse(382, 638, 26, 34, (255, 205, 90))
    # right arm holding the plate with the stolen slice
    cv.line(508, 636, 584, 620, 27, INK)
    cv.line(508, 636, 584, 620, 19, EGG_SHELL)
    cv.ellipse(624, 626, 84, 19, INK)
    cv.ellipse(624, 622, 78, 16, CREAM)
    cv.poly([(562, 620), (648, 532), (678, 620)], INK)
    cv.poly([(570, 616), (646, 542), (668, 616)], CAKE_PINK)
    cv.line(584, 592, 660, 592, 13, CAKE_CREAM)
    cv.line(596, 568, 654, 568, 10, CHOCO)
    cv.ellipse(646, 536, 17, 17, CHERRY)
    cv.ellipse(640, 530, 5, 6, (255, 200, 210))
    cv.ellipse(588, 622, 16, 14, EGG_SHELL)       # hand under the plate
    # face: glancing back at the sleeping guard
    cv.arc(362, 482, 22, math.pi * 1.15, math.pi * 1.8, 7, INK)
    cv.arc(452, 482, 22, math.pi * 1.2, math.pi * 1.85, 7, INK)
    eyes(cv, 407, 522, 45, look_x=-9, look_y=2, r=19)
    cv.ellipse(428, 584, 11, 14, INK)             # small round "o" mouth
    cv.ellipse(330, 562, 18, 11, BLUSH, 180)
    cv.ellipse(486, 562, 18, 11, BLUSH, 180)
    # left arm: finger pressed to lips — shhh
    cv.line(302, 644, 378, 606, 27, INK)
    cv.line(302, 644, 378, 606, 19, EGG_SHELL)
    cv.ellipse(390, 602, 17, 17, EGG_SHELL)
    cv.line(402, 606, 406, 562, 15, INK)
    cv.line(402, 606, 406, 562, 9, EGG_SHELL)
    # floppy nightcap with pompom
    cv.poly([(322, 452), (216, 388), (196, 430), (300, 500)], CAP_DARK)
    cv.ellipse(202, 402, 31, 31, CREAM)
    cv.ellipse(408, 448, 122, 62, CAP_BLUE)
    cv.rrect(290, 468, 236, 36, 17, CAP_DARK)
    for sx, sy in ((356, 430), (430, 414), (482, 442)):
        cv.star(sx, sy, 13, GOLD)


def write_png(cv, path):
    """Box-downscale the supersampled buffer and encode a PNG by hand."""
    raw = bytearray()
    src = cv.px
    for y in range(SIZE):
        raw.append(0)                              # filter: none
        top = (2 * y) * W * 3
        bot = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i = top + 6 * x
            j = bot + 6 * x
            raw.append((src[i] + src[i + 3] + src[j] + src[j + 3] + 2) // 4)
            raw.append((src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4] + 2) // 4)
            raw.append((src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5] + 2) // 4)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    cv = Canvas()
    draw_scene(cv)
    size = write_png(cv, out)
    print(f"wrote {out}: {SIZE}x{SIZE}, {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
