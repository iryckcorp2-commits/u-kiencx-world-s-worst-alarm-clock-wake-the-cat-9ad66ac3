#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

One caption-free funny image, drawn procedurally with the standard
library only (no network, no input files): a tiny twin-bell alarm
clock screams and rings with everything it has while a huge orange
cat sleeps blissfully across the whole bed, one giant paw pressing
the clock down like a snooze button.

Writes a deterministic 1024x1024 PNG to /output/entry.png (falling
back to ./entry.png where /output is not writable, for local runs).
"""

import math
import os
import struct
import zlib

SIZE = 1024          # output edge, pixels
SS = 2               # supersampling factor for smooth edges
W = SIZE * SS
OUT = (38, 32, 58)   # cartoon outline ink

# Palette: deep night room so the orange cat and red clock pop.
WALL = (38, 53, 94)
WALL_DARK = (30, 42, 78)
FLOOR = (24, 33, 62)
SKY = (20, 30, 66)
MOON = (250, 226, 150)
STAR = (255, 240, 190)
HEADBOARD = (107, 74, 122)
HEADBOARD_D = (88, 58, 104)
SHEET = (253, 243, 220)
PILLOW = (255, 250, 235)
BLANKET = (31, 138, 140)
BLANKET_D = (23, 110, 114)
BLANKET_L = (52, 168, 168)
CAT = (245, 155, 35)
CAT_D = (217, 119, 6)
CAT_L = (255, 196, 96)
CREAM = (255, 231, 190)
PINK = (244, 140, 160)
NOSE = (232, 96, 120)
CLOCK = (226, 59, 59)
CLOCK_D = (184, 38, 44)
FACE = (255, 248, 230)
GOLD = (250, 192, 64)
GOLD_D = (222, 154, 32)
WHITE = (255, 255, 255)
SWEAT = (120, 200, 245)
BUBBLE = (170, 215, 250)
BUCKET = (140, 160, 190)
BUCKET_D = (105, 125, 158)
WOOD = (150, 100, 64)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for yy in range(y0, y1 + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def blob(self, cx, cy, rx, ry, color, outline=7):
        """Filled ellipse with a cartoon ink outline."""
        self.ellipse(cx, cy, rx + outline, ry + outline, OUT)
        self.ellipse(cx, cy, rx, ry, color)

    def poly(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x1, y1, x2, y2, width, color):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.ellipse(x1, y1, width / 2, width / 2, color)
        self.ellipse(x2, y2, width / 2, width / 2, color)

    def arc(self, cx, cy, r, width, a0, a1, color):
        steps = max(8, int(abs(a1 - a0) * r / 6))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.ellipse(cx + r * math.cos(a), cy + r * math.sin(a),
                         width / 2, width / 2, color)

    def downsample(self):
        out = bytearray(SIZE * SIZE * 3)
        src, s = self.buf, SS
        for y in range(SIZE):
            for x in range(SIZE):
                r = g = b = 0
                for dy in range(s):
                    base = ((y * s + dy) * W + x * s) * 3
                    for dx in range(s):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * SIZE + x) * 3
                n = s * s
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return out


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def draw_room(c):
    c.rect(0, 0, SIZE, SIZE, WALL)
    c.rect(0, 880, SIZE, 144, FLOOR)
    # Round moon window, top left.
    c.blob(185, 185, 128, 128, SKY, outline=10)
    c.ellipse(185, 185, 128, 128, SKY)
    c.ellipse(150, 155, 44, 44, MOON)
    c.ellipse(172, 142, 40, 40, SKY)          # crescent bite
    for sx, sy, sr in [(245, 120, 6), (265, 200, 5), (120, 250, 5),
                       (225, 265, 4), (95, 130, 4)]:
        c.ellipse(sx, sy, sr, sr, STAR)
    c.line(185, 62, 185, 308, 10, HEADBOARD_D)  # window cross bars
    c.line(62, 185, 308, 185, 10, HEADBOARD_D)
    # Sparse wall stars, top right.
    for sx, sy, sr in [(520, 110, 6), (660, 70, 5), (810, 130, 6),
                       (930, 80, 5), (600, 190, 4), (900, 220, 4)]:
        c.ellipse(sx, sy, sr, sr, STAR)
    # Headboard.
    c.rect(56, 340, 912, 230, HEADBOARD)
    for x in range(120, 940, 118):
        c.rect(x, 356, 14, 198, HEADBOARD_D)
    c.ellipse(512, 342, 456, 30, HEADBOARD)
    # Pillow under the cat's head, peeking out on both sides.
    c.blob(800, 462, 232, 118, PILLOW, outline=7)
    c.ellipse(800, 444, 205, 92, WHITE)
    # Mattress and blanket.
    c.rect(36, 540, 952, 360, SHEET)
    c.rect(36, 540, 952, 26, WHITE)
    c.rect(36, 660, 952, 240, BLANKET)
    for x in range(36, 990, 92):               # wavy blanket top edge
        c.ellipse(x + 46, 662, 52, 34, BLANKET)
    c.rect(36, 700, 952, 20, BLANKET_L)
    c.rect(36, 856, 952, 44, BLANKET_D)
    for x in range(120, 960, 150):             # blanket dots
        c.ellipse(x, 790, 13, 13, BLANKET_L)
        c.ellipse(x + 70, 830, 10, 10, BLANKET_L)


def draw_cat(c):
    # Tail draped over the front edge of the bed, curling at the tip.
    c.line(548, 798, 508, 884, 62, OUT)
    c.line(548, 798, 508, 884, 46, CAT)
    c.line(508, 884, 452, 922, 58, OUT)
    c.line(508, 884, 452, 922, 42, CAT)
    c.blob(436, 928, 38, 27, CAT, outline=6)
    c.line(478, 878, 496, 918, 12, CAT_D)
    c.line(438, 902, 446, 944, 12, CAT_D)
    # Enormous sprawled body across the bed.
    c.blob(625, 615, 335, 195, CAT, outline=8)
    c.ellipse(605, 685, 205, 108, CAT_L)       # belly
    c.ellipse(605, 698, 168, 86, CREAM)
    # Second front paw flopped limply across the belly.
    c.blob(712, 728, 72, 42, CAT, outline=6)
    for tx in (668, 700, 732, 760):
        c.arc(tx, 752, 15, 6, math.radians(20), math.radians(160), CAT_D)
    for x, y in [(430, 500), (520, 468), (620, 458), (720, 475)]:
        c.line(x, y, x + 16, y + 52, 17, CAT_D)   # back stripes
    # Hind paw flopped over the blanket edge, toe beans up.
    c.blob(855, 815, 105, 62, CAT, outline=7)
    c.ellipse(855, 828, 42, 30, PINK)
    for tx in (795, 838, 880, 918):
        c.ellipse(tx, 782, 17, 21, PINK)
    # Head sunk into the pillow.
    c.poly([(688, 360), (716, 238), (792, 322)], OUT)      # ear L outline
    c.poly([(700, 352), (722, 266), (776, 326)], CAT)
    c.poly([(716, 338), (730, 292), (760, 328)], PINK)
    c.poly([(872, 330), (946, 238), (958, 372)], OUT)      # ear R outline
    c.poly([(884, 332), (938, 268), (946, 362)], CAT)
    c.poly([(902, 330), (932, 292), (934, 344)], PINK)
    c.blob(818, 448, 162, 148, CAT, outline=8)
    for x in (762, 818, 874):                              # forehead stripes
        c.line(x, 318, x, 366, 15, CAT_D)
    c.ellipse(818, 522, 92, 62, CREAM)                     # muzzle
    c.ellipse(748, 500, 34, 22, PINK)                      # cheeks
    c.ellipse(888, 500, 34, 22, PINK)
    # Blissfully closed eyes: happy downward arcs.
    c.arc(752, 448, 34, 11, math.radians(15), math.radians(165), OUT)
    c.arc(884, 448, 34, 11, math.radians(15), math.radians(165), OUT)
    # Nose and tiny contented smile.
    c.poly([(800, 498), (836, 498), (818, 520)], NOSE)
    c.arc(800, 522, 20, 8, math.radians(10), math.radians(150), OUT)
    c.arc(838, 522, 20, 8, math.radians(30), math.radians(170), OUT)
    # Whiskers.
    for dy, tilt in [(-16, -14), (2, 0), (20, 14)]:
        c.line(726, 512 + dy, 622, 512 + dy + tilt, 6, WHITE)
        c.line(910, 512 + dy, 1012, 512 + dy + tilt, 6, WHITE)
    # Sleep bubbles rising clear of the head: no letters, just bubbles.
    for bx, by, br in [(905, 292, 15), (945, 228, 21), (968, 152, 28)]:
        c.ellipse(bx, by, br + 5, br + 5, BUBBLE)
        c.ellipse(bx, by, br, br, WALL)
        c.ellipse(bx - br // 3, by - br // 3, max(4, br // 4),
                  max(4, br // 4), WHITE)


def draw_clock(c):
    cx, cy = 252, 648
    # Splayed, buckling legs.
    c.line(cx - 58, cy + 82, cx - 105, cy + 150, 20, OUT)
    c.line(cx - 58, cy + 82, cx - 105, cy + 150, 12, CLOCK_D)
    c.line(cx + 58, cy + 82, cx + 112, cy + 142, 20, OUT)
    c.line(cx + 58, cy + 82, cx + 112, cy + 142, 12, CLOCK_D)
    c.blob(cx - 112, cy + 156, 30, 15, CLOCK_D, outline=5)
    c.blob(cx + 120, cy + 148, 30, 15, CLOCK_D, outline=5)
    # Twin bells, tilted by the strain, with a frantic hammer.
    c.line(cx - 70, cy - 78, cx - 112, cy - 128, 16, OUT)
    c.line(cx + 70, cy - 78, cx + 112, cy - 128, 16, OUT)
    c.blob(cx - 122, cy - 138, 56, 42, GOLD, outline=7)
    c.blob(cx + 122, cy - 138, 56, 42, GOLD, outline=7)
    c.ellipse(cx - 138, cy - 152, 20, 12, WHITE)
    c.ellipse(cx + 106, cy - 152, 20, 12, WHITE)
    c.line(cx, cy - 92, cx + 26, cy - 142, 12, OUT)
    c.blob(cx + 32, cy - 150, 17, 17, CLOCK_D, outline=5)
    # Ringing arcs around the bells.
    for r in (86, 118):
        c.arc(cx - 122, cy - 138, r, 9, math.radians(150),
              math.radians(255), GOLD)
        c.arc(cx + 122, cy - 138, r, 9, math.radians(-75),
              math.radians(30), GOLD)
    # Squashed round body and face (tick marks only, no numerals).
    c.blob(cx, cy, 118, 104, CLOCK, outline=8)
    c.ellipse(cx, cy, 94, 82, FACE)
    for i in range(12):
        a = i * math.pi / 6
        r1 = 66 if i % 3 == 0 else 72
        c.line(cx + r1 * math.cos(a), cy + r1 * math.sin(a) * 0.88,
               cx + 84 * math.cos(a), cy + 84 * math.sin(a) * 0.88,
               7 if i % 3 == 0 else 5, OUT)
    # Hands at seven sharp: wake-up time, long ignored.
    c.line(cx, cy - 6, cx, cy - 58, 10, OUT)
    c.line(cx, cy - 6, cx - 42, cy + 30, 13, OUT)
    c.ellipse(cx, cy - 6, 10, 10, CLOCK_D)
    # Bulging eyes staring up at the paw.
    for ex in (cx - 40, cx + 40):
        c.blob(ex, cy - 38, 21, 24, WHITE, outline=5)
        c.ellipse(ex, cy - 50, 8, 10, OUT)
        c.ellipse(ex - 3, cy - 54, 3, 3, WHITE)
    # Wide screaming mouth.
    c.blob(cx, cy + 46, 30, 24, (120, 30, 40), outline=5)
    c.ellipse(cx, cy + 58, 18, 10, PINK)
    # One arm banging a cymbal low by its side, the other flailing.
    c.line(cx + 108, cy + 30, cx + 172, cy + 92, 24, OUT)
    c.line(cx + 108, cy + 30, cx + 172, cy + 92, 15, CLOCK)
    c.blob(cx + 198, cy + 108, 50, 16, GOLD, outline=6)
    c.ellipse(cx + 198, cy + 104, 17, 8, GOLD_D)
    for r in (66, 92):                         # cymbal clang arcs
        c.arc(cx + 198, cy + 108, r, 8, math.radians(-55),
              math.radians(35), GOLD)
    c.line(cx - 108, cy + 24, cx - 162, cy + 66, 24, OUT)
    c.line(cx - 108, cy + 24, cx - 162, cy + 66, 15, CLOCK)
    c.blob(cx - 172, cy + 72, 19, 19, CLOCK_D, outline=5)
    # Sweat drops flying off.
    for sx, sy in [(cx - 150, cy - 70), (cx + 158, cy - 96),
                   (cx - 132, cy + 6)]:
        c.poly([(sx, sy - 26), (sx - 13, sy + 8), (sx + 13, sy + 8)], SWEAT)
        c.ellipse(sx, sy + 8, 13, 12, SWEAT)


def draw_paw_and_props(c):
    # The giant front paw pressing the clock down like a snooze button.
    c.line(545, 552, 352, 505, 92, OUT)
    c.line(545, 552, 352, 505, 74, CAT)
    c.blob(278, 500, 104, 66, CAT, outline=8)  # paw squashing the bells
    c.ellipse(278, 468, 58, 28, CAT_L)
    for tx in (212, 256, 300, 342):            # pink toe beans on the paw
        c.ellipse(tx, 540, 19, 15, PINK)
        c.arc(tx, 522, 17, 6, math.radians(200), math.radians(340), CAT_D)
    c.ellipse(278, 508, 34, 22, PINK)          # main paw pad
    # Failed attempt: an empty bucket standing in its own puddle.
    c.ellipse(170, 1002, 118, 17, SWEAT)       # spilled water puddle
    c.poly([(92, 918), (210, 918), (194, 1004), (108, 1004)], OUT)
    c.poly([(101, 925), (201, 925), (187, 997), (115, 997)], BUCKET)
    c.ellipse(151, 920, 59, 15, BUCKET_D)
    c.ellipse(151, 920, 45, 9, FLOOR)
    c.line(210, 932, 256, 968, 9, BUCKET_D)    # bucket handle, flopped


def main():
    c = Canvas()
    draw_room(c)
    draw_cat(c)
    draw_clock(c)
    draw_paw_and_props(c)
    pixels = c.downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, pixels)
    except OSError:
        path = "entry.png"
        size = write_png(path, pixels)
    print(f"wrote {path}: {SIZE}x{SIZE}, {size} bytes")


if __name__ == "__main__":
    main()
