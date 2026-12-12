#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A pure-stdlib deterministic rasteriser (no Pillow in the grading image)
that draws one frame: the fridge door has just opened at 3 a.m. and the
food's secret party is caught in the bulb light -- a milk carton on
lookout, a birthday cake with a slice already missing pretending nothing
happened, two pickles mid poker game, and the eggs below, all frozen and
staring straight at whoever opened the door.
"""
import math
import os
import struct
import zlib

W = H = 1024
INK = (24, 32, 48)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def px(self, x, y, color, alpha=1.0):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if alpha >= 1.0:
                self.buf[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.buf[i + k] = int(self.buf[i + k] * (1 - alpha) + color[k] * alpha)

    def span(self, x0, x1, y, color, alpha=1.0):
        x0, x1 = max(0, x0), min(W, x1)
        if x1 <= x0 or not (0 <= y < H):
            return
        i = (y * W + x0) * 3
        j = (y * W + x1) * 3
        if alpha >= 1.0:
            self.buf[i:j] = bytes(color) * (x1 - x0)
        else:
            for k in range(i, j):
                self.buf[k] = int(self.buf[k] * (1 - alpha) + color[(k - i) % 3] * alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, y0), min(H, y1)):
            self.span(x0, x1, y, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        for y in range(max(0, y0), min(H, y1)):
            cy = min(max(y, y0 + r), y1 - r - 1)
            inset = r - int(math.sqrt(max(0, r * r - (y - cy) ** 2)))
            self.span(x0 + inset, x1 - inset, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
            dx = int(rx * math.sqrt(max(0.0, 1 - ((y - cy) / ry) ** 2)))
            self.span(cx - dx, cx + dx + 1, y, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(int(nodes[i]), int(nodes[i + 1]) + 1, y, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        r = width / 2.0
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy or 1
        for y in range(max(0, int(min(y0, y1) - r - 1)), min(H, int(max(y0, y1) + r + 2))):
            for x in range(max(0, int(min(x0, x1) - r - 1)), min(W, int(max(x0, x1) + r + 2))):
                t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
                if (x - (x0 + t * dx)) ** 2 + (y - (y0 + t * dy)) ** 2 <= r * r:
                    self.px(x, y, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = 40
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (int(cx + r * math.cos(a)), int(cy + r * math.sin(a)))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def eyes(c, cx, cy, gap, r, look_x=0, look_y=2):
    for s in (-1, 1):
        ex = cx + s * gap
        c.ellipse(ex, cy, r + 3, r + 5, INK)
        c.ellipse(ex, cy, r, r + 2, (255, 255, 255))
        c.ellipse(ex + look_x, cy + look_y, max(3, r // 2), max(4, r // 2 + 1), INK)
        c.ellipse(ex + look_x - 2, cy + look_y - 3, 2, 2, (255, 255, 255))
        # raised, caught-in-the-act eyebrows
        c.line(ex - r, cy - r - 12, ex + r, cy - r - 18, 5, INK)


def party_hat(c, cx, cy, w, h, color):
    c.poly([(cx - w // 2, cy), (cx + w // 2, cy), (cx + 8, cy - h)], INK)
    c.poly([(cx - w // 2 + 5, cy - 4), (cx + w // 2 - 5, cy - 4), (cx + 8, cy - h + 6)], color)
    c.line(cx - w // 4, cy - h // 3, cx + w // 4, cy - h // 3 - 4, 7, (255, 255, 255))
    c.ellipse(cx + 8, cy - h, 11, 11, INK)
    c.ellipse(cx + 8, cy - h, 8, 8, (255, 214, 64))


def draw():
    c = Canvas()
    # --- dark kitchen around the fridge ---
    for y in range(H):
        t = y / H
        c.rect(0, y, W, y + 1, (int(8 + 14 * t), int(12 + 18 * t), int(30 + 26 * t)))
    for i in range(46):  # faint stars / dust in the dark
        c.ellipse((i * 173 + 41) % W, (i * 97 + 23) % 900, 2, 2, (120, 140, 190), 0.5)

    # --- fridge body and glowing interior ---
    c.rrect(96, 44, 928, 980, 42, INK)
    c.rrect(104, 52, 920, 972, 38, (168, 186, 196))
    c.rrect(140, 88, 884, 936, 30, INK)
    for y in range(96, 928):
        t = (y - 96) / 832
        c.rect(148, y, 876, y + 1, (int(226 - 46 * t), int(246 - 40 * t), int(238 - 34 * t)))
    # rounded interior corners back over the gradient
    c.rrect(140, 88, 884, 150, 30, (226, 246, 238))
    c.rect(148, 880, 876, 928, (182, 208, 204))
    # door handle on the frame
    c.rrect(892, 330, 908, 560, 8, (90, 108, 120))

    # --- bulb, glow and light cone ---
    c.poly([(512, 150), (210, 720), (814, 720)], (255, 236, 170), 0.20)
    for r, a in ((150, 0.10), (104, 0.14), (66, 0.20)):
        c.ellipse(512, 158, r, r, (255, 240, 180), a)
    c.rect(492, 96, 532, 128, (90, 108, 120))
    c.ellipse(512, 158, 34, 34, INK)
    c.ellipse(512, 158, 29, 29, (255, 226, 130))
    c.ellipse(501, 147, 9, 9, (255, 252, 230))

    # --- clock on the back wall: exactly 3:00, no numerals needed ---
    c.ellipse(786, 196, 52, 52, INK)
    c.ellipse(786, 196, 46, 46, (255, 255, 255))
    for k in range(12):
        a = k * math.pi / 6
        c.ellipse(int(786 + 38 * math.sin(a)), int(196 - 38 * math.cos(a)), 3, 3, INK)
    c.line(786, 196, 786, 164, 7, INK)          # minute hand up
    c.line(786, 196, 816, 196, 9, (214, 48, 64))  # hour hand on 3
    c.ellipse(786, 196, 6, 6, INK)

    # --- party bunting strung across the top shelf ---
    flag_colors = [(239, 83, 80), (255, 202, 40), (66, 165, 245), (102, 187, 106), (171, 71, 188)]
    for seg, (x0, x1) in enumerate(((168, 500), (524, 856))):
        prev = None
        for i in range(33):
            t = i / 32
            x = int(x0 + (x1 - x0) * t)
            y = int(196 + 52 * math.sin(math.pi * t))
            if prev:
                c.line(prev[0], prev[1], x, y, 4, INK)
            prev = (x, y)
        for j in range(6):
            t = (j + 0.5) / 6
            x = int(x0 + (x1 - x0) * t)
            y = int(196 + 52 * math.sin(math.pi * t))
            c.poly([(x - 24, y), (x + 24, y), (x, y + 46)], INK)
            c.poly([(x - 19, y + 3), (x + 19, y + 3), (x, y + 40)],
                   flag_colors[(seg * 6 + j) % len(flag_colors)])

    # --- top shelf with quiet onlookers ---
    c.rrect(164, 384, 860, 402, 8, (140, 180, 186))
    c.rect(164, 402, 860, 410, (90, 130, 138))
    # jam jar
    c.rrect(206, 292, 282, 386, 16, INK)
    c.rrect(212, 298, 276, 380, 13, (196, 44, 74))
    c.rrect(200, 272, 288, 300, 10, (255, 202, 40))
    eyes(c, 244, 332, 17, 9)
    c.arc(244, 348, 13, 0.25, math.pi - 0.25, 5, INK)
    # sauce bottle
    c.rrect(330, 300, 392, 386, 14, INK)
    c.rrect(336, 306, 386, 380, 11, (240, 120, 40))
    c.poly([(342, 302), (380, 302), (372, 258), (350, 258)], INK)
    c.rect(348, 240, 374, 262, (214, 48, 64))
    eyes(c, 361, 338, 15, 8)
    c.ellipse(361, 362, 8, 10, INK)  # little "o" of surprise
    # leftover tub, lid ajar
    c.rrect(596, 316, 724, 386, 14, INK)
    c.rrect(602, 322, 718, 380, 11, (250, 244, 220))
    c.poly([(590, 318), (700, 292), (730, 308), (620, 334)], (120, 200, 210))
    eyes(c, 660, 348, 18, 9)
    c.arc(660, 366, 14, math.pi + 0.4, 2 * math.pi - 0.4, 5, INK)  # worried frown

    # --- confetti frozen mid-air ---
    for i in range(70):
        x = 190 + (i * 137) % 650
        y = 430 + (i * 89) % 240
        col = flag_colors[i % len(flag_colors)]
        if i % 3 == 0:
            c.ellipse(x, y, 6, 6, col)
        else:
            c.line(x - 8, y, x + 8, y + (6 if i % 2 else -6), 6, col)

    # --- main shelf: the party table ---
    c.rrect(158, 700, 866, 724, 10, (140, 180, 186))
    c.rect(158, 724, 866, 734, (90, 130, 138))
    for cx in (262, 524, 748):
        c.ellipse(cx, 702, 108, 14, (60, 90, 96), 0.35)

    # milk carton on lookout, finger to its lips
    c.poly([(196, 470), (262, 408), (328, 470)], INK)
    c.poly([(204, 468), (262, 416), (320, 468)], (66, 165, 245))
    c.rrect(192, 466, 332, 702, 10, INK)
    c.rrect(200, 474, 324, 694, 8, (252, 252, 250))
    c.rect(200, 586, 324, 646, (66, 165, 245))
    c.ellipse(262, 616, 30, 20, (255, 255, 255))
    eyes(c, 262, 528, 30, 15)
    c.ellipse(262, 566, 10, 13, INK)  # shushing mouth
    c.line(322, 610, 282, 574, 17, INK)   # arm raised to lips
    c.line(322, 610, 282, 574, 11, (252, 252, 250))
    c.ellipse(278, 570, 13, 13, INK)
    c.ellipse(278, 570, 10, 10, (252, 252, 250))
    c.line(202, 620, 168, 668, 17, INK)
    c.line(202, 620, 168, 668, 11, (252, 252, 250))
    party_hat(c, 234, 464, 64, 62, (239, 83, 80))

    # birthday cake, one slice already gone, pretending it was never touched
    c.ellipse(524, 694, 138, 20, INK)
    c.ellipse(524, 690, 132, 18, (220, 232, 238))
    c.rrect(402, 556, 646, 692, 18, INK)
    c.rrect(410, 564, 638, 684, 14, (250, 168, 196))
    c.rect(410, 622, 638, 648, (255, 240, 214))  # cream layer
    c.ellipse(524, 566, 114, 30, INK)
    c.ellipse(524, 562, 108, 27, (255, 240, 246))  # frosting top
    for x in (436, 486, 560, 610):  # frosting drips
        c.ellipse(x, 588, 15, 22, (255, 240, 246))
    # the missing slice: a wedge of bare shelf-coloured emptiness
    c.poly([(524, 562), (646, 606), (646, 692), (560, 692)], (206, 232, 226))
    c.poly([(524, 562), (560, 692), (596, 692), (548, 574)], (255, 214, 170))  # cut face
    c.line(524, 562, 560, 692, 6, INK)
    c.line(524, 562, 646, 606, 6, INK)
    eyes(c, 486, 600, 27, 14, look_x=4)
    c.arc(486, 634, 16, math.pi + 0.5, 2 * math.pi - 0.5, 6, INK)  # guilty frown
    c.ellipse(442, 626, 14, 9, (244, 120, 150), 0.8)  # blush
    # cherry and a sweat drop
    c.line(470, 540, 492, 506, 6, (90, 60, 40))
    c.ellipse(466, 548, 20, 20, INK)
    c.ellipse(466, 548, 16, 16, (214, 48, 64))
    c.ellipse(460, 542, 5, 5, (255, 255, 255))
    c.poly([(420, 520), (406, 552), (434, 552)], (100, 190, 240))
    c.ellipse(420, 550, 14, 12, (100, 190, 240))
    party_hat(c, 452, 548, 70, 80, (171, 71, 188))
    # the stolen slice on its own little plate, bite taken out
    c.ellipse(636, 700, 58, 12, INK)
    c.ellipse(636, 697, 53, 10, (220, 232, 238))
    c.poly([(596, 696), (676, 696), (636, 638)], INK)
    c.poly([(604, 692), (668, 692), (636, 646)], (250, 168, 196))
    c.ellipse(636, 640, 17, 14, (206, 232, 226))  # the bite

    # two pickles mid poker game, cards in hand, chips on the shelf
    for cx, tilt in ((716, -8), (812, 8)):
        c.ellipse(cx, 596, 44, 108, INK)
        c.ellipse(cx, 596, 38, 102, (96, 176, 84))
        c.ellipse(cx - 13, 596, 13, 88, (128, 204, 110))
        for bx, by in ((-18, 530), (16, 566), (-14, 640), (18, 664)):
            c.ellipse(cx + bx, by, 6, 6, (70, 140, 62))
        eyes(c, cx, 540, 17, 10, look_x=tilt // 2)
        c.ellipse(cx, 574, 9, 11, INK)
    # playing cards fanned in front of them
    for cx, cy, dot in ((700, 648, (214, 48, 64)), (742, 656, INK),
                        (792, 656, (214, 48, 64)), (834, 648, INK)):
        c.rrect(cx - 27, cy - 38, cx + 27, cy + 38, 8, INK)
        c.rrect(cx - 22, cy - 33, cx + 22, cy + 33, 6, (255, 255, 255))
        c.ellipse(cx, cy, 11, 11, dot)
        c.ellipse(cx - 13, cy - 20, 5, 5, dot)
        c.ellipse(cx + 13, cy + 20, 5, 5, dot)
    # poker chips
    for cx, col in ((856, (66, 120, 220)),):
        for k in range(4):
            c.ellipse(cx, 694 - k * 9, 24, 8, INK)
            c.ellipse(cx, 692 - k * 9, 21, 7, col)
    party_hat(c, 812, 500, 66, 76, (66, 165, 245))

    # --- bottom shelf: the audience below ---
    c.rrect(164, 892, 860, 912, 8, (140, 180, 186))
    # eggs in their carton
    c.rrect(196, 838, 420, 894, 12, INK)
    c.rrect(203, 845, 413, 887, 9, (196, 164, 120))
    for cx in (248, 308, 368):
        c.ellipse(cx, 812, 34, 44, INK)
        c.ellipse(cx, 812, 29, 39, (255, 250, 238))
        eyes(c, cx, 806, 12, 7, look_y=-2)
        c.ellipse(cx, 830, 6, 8, INK)
    # cheese wedge
    c.poly([(486, 892), (640, 892), (640, 788)], INK)
    c.poly([(496, 884), (632, 884), (632, 800)], (255, 202, 40))
    for hx, hy, hr in ((596, 852, 15), (548, 868, 11), (618, 820, 9)):
        c.ellipse(hx, hy, hr, hr, (232, 164, 28))
    eyes(c, 574, 838, 16, 9, look_y=-2)
    c.arc(574, 858, 12, 0.3, math.pi - 0.3, 5, INK)
    # carrot leaning in to listen
    c.poly([(700, 892), (788, 892), (800, 764)], INK)
    c.poly([(710, 884), (778, 884), (790, 776)], (244, 124, 40))
    for lx, ly in ((800, 764), (772, 744), (824, 748)):
        c.line(796, 776, lx, ly, 12, (76, 170, 80))
    eyes(c, 754, 838, 14, 8, look_y=-2)
    c.ellipse(754, 864, 7, 9, INK)
    return c


def png_bytes(c):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += c.buf[y * W * 3:(y + 1) * W * 3]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    data = png_bytes(draw())
    assert len(data) <= 1_048_576, len(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):  # contents only, never /output itself
        path = os.path.join(out_dir, name)
        if os.path.isfile(path):
            os.remove(path)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
