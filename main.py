#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

Draws one wordless comedy picture with the standard library only:
a proud guard dog (cap, star badge) cheerfully serving a tray of
cookies to a delighted raccoon who is stuffing a sack on the kitchen
counter. No text anywhere; the joke is faces, poses and staging.

Rendered at 2x and box-downsampled for anti-aliasing, then written
as a PNG with a hand-rolled encoder (zlib + struct).
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)

INK = (74, 44, 26)         # warm dark brown outline


def _span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(col) * n


def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, x * S, (x + w) * S - 1, col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    if rot == 0.0:
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            _span(yy, cx - dx, cx + dx, col)
        return
    c, s = math.cos(rot), math.sin(rot)
    ext = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
    ey = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    for yy in range(int(cy - ey), int(cy + ey) + 1):
        dy = yy - cy
        # solve ((dx c + dy s)/rx)^2 + ((-dx s + dy c)/ry)^2 = 1 for dx
        a = (c / rx) ** 2 + (s / ry) ** 2
        b = 2 * dy * c * s * (1 / rx ** 2 - 1 / ry ** 2)
        cc = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
        disc = b * b - 4 * a * cc
        if disc < 0:
            continue
        r = math.sqrt(disc)
        _span(yy, cx + (-b - r) / (2 * a), cx + (-b + r) / (2 * a), col)


def poly(pts, col):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i], xs[i + 1], col)


def line(x1, y1, x2, y2, w, col):
    """Thick round-capped line."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    ellipse(x1, y1, w / 2, w / 2, col)
    ellipse(x2, y2, w / 2, w / 2, col)


def arc(cx, cy, r, a0, a1, w, col):
    steps = max(8, int(abs(a1 - a0) * r / 6))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p


def oellipse(cx, cy, rx, ry, col, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)


def opoly(pts, col, ow=7):
    poly(pts, col)
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        line(x1, y1, x2, y2, ow, INK)


def star(cx, cy, r, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, col)


def heart(cx, cy, s, col):
    ellipse(cx - s * 0.45, cy - s * 0.25, s * 0.55, s * 0.55, col)
    ellipse(cx + s * 0.45, cy - s * 0.25, s * 0.55, s * 0.55, col)
    poly([(cx - s * 0.95, cy), (cx + s * 0.95, cy), (cx, cy + s * 1.1)], col)


def cookie(cx, cy, r):
    oellipse(cx, cy, r, r * 0.92, (222, 164, 92), ow=5)
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.05, 0.1),
                   (-0.45, 0.35), (0.5, 0.3), (-0.05, -0.65)):
        ellipse(cx + dx * r, cy + dy * r, r * 0.16, r * 0.16, (110, 64, 32))


def draw():
    # ---- kitchen backdrop -------------------------------------------
    rect(0, 0, W, H, (255, 231, 190))                    # warm wall
    for x in range(0, W, 128):                           # tile seams
        rect(x, 0, 3, 640, (246, 214, 164))
    for y in range(0, 640, 128):
        rect(0, y, W, 3, (246, 214, 164))
    rect(0, 880, W, 144, (176, 106, 58))                 # floor
    for x in range(-200, W, 170):
        line(x, 1024, x + 90, 880, 5, (150, 86, 44))
    rect(0, 868, W, 14, (140, 80, 40))

    # night window, top left (the heist happens after dark)
    rect(56, 52, 252, 300, (94, 58, 34))
    rect(72, 68, 220, 268, (38, 52, 104))
    ellipse(150, 140, 38, 38, (255, 240, 180))           # moon
    ellipse(134, 130, 34, 34, (38, 52, 104))
    for sx, sy in ((110, 110), (150, 190), (105, 270), (255, 240), (185, 300)):
        star(sx, sy, 11, (255, 246, 200))
    rect(174, 68, 10, 268, (94, 58, 34))
    rect(72, 194, 220, 10, (94, 58, 34))
    opoly([(56, 52), (128, 52), (104, 300), (56, 352)], (214, 84, 84), 5)
    opoly([(308, 52), (236, 52), (260, 300), (308, 352)], (214, 84, 84), 5)

    # shelf with jars, top right
    rect(560, 196, 420, 18, (140, 88, 48))
    for jx, jc in ((600, (240, 120, 110)), (700, (120, 190, 170)),
                   (800, (250, 200, 90)), (900, (170, 150, 230))):
        oellipse(jx, 150, 38, 46, (235, 245, 248), ow=5)
        ellipse(jx, 162, 30, 32, jc)
        rect(jx - 30, 96, 60, 16, (120, 72, 40))

    # ---- counter -----------------------------------------------------
    rect(430, 592, 594, 300, (62, 140, 138))             # cabinets
    for cx in (520, 700, 880):
        rect(cx - 72, 630, 144, 210, (52, 124, 122))
        rect(cx - 72, 630, 144, 8, (40, 104, 102))
        ellipse(cx, 662, 26, 9, (250, 210, 110))         # handle
    opoly([(408, 556), (1024, 556), (1024, 606), (408, 606)],
          (196, 128, 70), 6)                             # counter top
    rect(408, 556, 616, 14, (222, 158, 92))

    # tipped cookie jar spilling on the counter
    ellipse(560, 520, 52, 40, (235, 245, 248), rot=0.5)
    arc(560, 520, 50, 2.6, 5.6, 7, INK)
    ellipse(612, 492, 30, 14, (120, 72, 40), rot=0.5)    # lid off
    for cx, cy, r in ((640, 540, 26), (690, 548, 22), (600, 552, 18)):
        cookie(cx, cy, r)

    # ---- the guard dog ----------------------------------------------
    GOLD = (238, 172, 84)
    CREAM = (255, 236, 196)
    BROWN = (160, 102, 52)
    # wagging tail behind body, with motion arcs
    arc(150, 760, 105, 2.6, 4.6, 48, BROWN)
    arc(150, 760, 105, 2.6, 4.6, 32, GOLD)
    arc(56, 640, 44, 3.4, 5.2, 9, (200, 140, 80))
    arc(84, 606, 44, 3.4, 5.2, 9, (200, 140, 80))
    # body + belly
    oellipse(288, 690, 178, 218, GOLD, ow=8)
    ellipse(300, 730, 112, 158, CREAM)
    # hind feet
    oellipse(178, 918, 86, 42, GOLD, ow=7)
    oellipse(408, 918, 86, 42, GOLD, ow=7)
    for fx in (150, 190, 380, 420):
        line(fx, 892, fx, 922, 7, INK)
    # left arm up: big thumbs-up
    line(168, 640, 92, 536, 74, INK)
    line(168, 640, 92, 536, 58, GOLD)
    oellipse(88, 508, 46, 50, GOLD, ow=7)               # paw fist
    line(98, 486, 86, 428, 58, INK)                    # thumb
    line(98, 486, 86, 428, 44, GOLD)
    ellipse(85, 424, 21, 22, CREAM)
    for fx in (64, 88, 112):
        arc(fx, 516, 17, 0.2, 2.9, 6, INK)
    # right arm stretched out, waiter-style, holding the tray
    line(420, 648, 588, 572, 74, INK)
    line(420, 648, 588, 572, 58, GOLD)
    # ears
    oellipse(168, 330, 56, 128, BROWN, rot=0.35, ow=7)
    oellipse(452, 330, 56, 128, BROWN, rot=-0.35, ow=7)
    # head
    oellipse(310, 348, 162, 150, GOLD, ow=8)
    ellipse(310, 282, 96, 62, (246, 190, 104))           # forehead light
    # guard cap, tilted, star badge on it
    ellipse(310, 238, 158, 92, INK)                      # cap dome
    ellipse(310, 232, 148, 84, (52, 74, 140))
    opoly([(172, 252), (448, 252), (440, 300), (180, 300)],
          (38, 54, 108), 7)                              # cap band
    ellipse(430, 308, 78, 20, INK)                       # brim
    ellipse(430, 304, 74, 17, (30, 42, 88))
    star(310, 276, 27, (255, 206, 64))
    # dopey proud face: half-lidded eyes glancing at the raccoon
    for ex in (252, 368):
        oellipse(ex, 368, 34, 38, (255, 252, 244), ow=6)
        ellipse(ex + 13, 380, 15, 17, (40, 28, 20))      # pupil low-right
        ellipse(ex + 18, 373, 5, 6, (255, 255, 255))
        arc(ex, 356, 36, math.pi * 1.05, math.pi * 1.95, 15, GOLD)  # lid
        arc(ex, 340, 40, math.pi * 1.1, math.pi * 1.9, 9, INK)      # brow
    # muzzle, nose, huge grin with tongue lolling out
    oellipse(312, 452, 104, 72, CREAM, ow=7)
    oellipse(312, 414, 42, 30, (52, 36, 30), ow=5)
    ellipse(298, 404, 13, 9, (255, 255, 255))
    poly([(240, 452), (384, 452), (368, 520), (312, 542), (256, 520)],
         (120, 44, 44))                                  # open mouth
    for tx in (268, 300, 332):                           # top teeth
        rect(tx, 452, 26, 26, (255, 252, 244))
    opoly([(282, 512), (342, 512), (336, 586), (312, 600), (288, 586)],
          (244, 120, 140), 6)                            # tongue
    line(312, 528, 312, 580, 6, (214, 88, 110))
    arc(238, 448, 26, 2.6, 4.4, 8, INK)                  # grin creases
    arc(388, 448, 26, -1.3, 0.55, 8, INK)
    ellipse(196, 452, 30, 18, (248, 160, 130))           # blush
    ellipse(428, 452, 30, 18, (248, 160, 130))
    # red collar with a big gold star badge
    arc(310, 500, 128, 0.35, math.pi - 0.35, 34, INK)
    arc(310, 500, 128, 0.35, math.pi - 0.35, 22, (206, 52, 52))
    star(310, 636, 38, (255, 206, 64))
    arc(310, 636, 40, 0, math.pi * 2, 5, (196, 140, 30))
    # tray of cookies on the outstretched paw
    oellipse(600, 552, 34, 30, GOLD, ow=6)               # paw under tray
    ellipse(606, 524, 112, 25, INK)
    ellipse(606, 518, 112, 25, (206, 216, 224))
    ellipse(606, 514, 96, 18, (232, 240, 246))
    cookie(552, 490, 33)
    cookie(612, 478, 37)
    cookie(666, 492, 31)
    cookie(584, 452, 29)
    cookie(642, 450, 27)
    heart(540, 392, 20, (240, 90, 110))
    heart(770, 360, 16, (240, 90, 110))

    # ---- the raccoon thief on the counter ---------------------------
    GREY = (150, 152, 162)
    DGREY = (104, 106, 118)
    # big striped tail curling up behind
    arc(918, 470, 96, -2.9, 0.9, 62, INK)
    arc(918, 470, 96, -2.9, 0.9, 48, GREY)
    for a in (-2.5, -1.9, -1.3, -0.7, -0.1, 0.5):
        x = 918 + 96 * math.cos(a); y = 470 + 96 * math.sin(a)
        ellipse(x, y, 26, 26, DGREY)
    # body sitting on the counter
    oellipse(828, 470, 88, 92, GREY, ow=7)
    ellipse(822, 500, 54, 60, (226, 228, 234))
    oellipse(772, 556, 44, 22, DGREY, ow=6)              # feet
    oellipse(884, 556, 44, 22, DGREY, ow=6)
    # ears
    opoly([(756, 330), (742, 262), (806, 300)], GREY, 6)
    opoly([(900, 330), (914, 262), (850, 300)], GREY, 6)
    poly([(762, 312), (756, 282), (790, 300)], (244, 170, 180))
    poly([(894, 312), (900, 282), (866, 300)], (244, 170, 180))
    # head with bandit mask
    oellipse(828, 368, 92, 82, GREY, ow=7)
    ellipse(828, 404, 58, 44, (240, 240, 244))           # muzzle patch
    poly([(742, 338), (914, 338), (906, 392), (828, 404), (750, 392)],
         (52, 52, 62))                                   # mask band
    for ex in (790, 866):
        ellipse(ex, 364, 19, 21, (255, 252, 244))
        ellipse(ex - 5, 368, 9, 11, (30, 26, 24))        # glancing at dog
        ellipse(ex - 8, 362, 3.5, 4, (255, 255, 255))
    oellipse(828, 398, 17, 12, (52, 40, 38), ow=4)       # nose
    arc(828, 404, 34, 0.25, math.pi - 0.25, 8, INK)     # smug grin
    rect(812, 430, 15, 20, (255, 252, 244))              # buck teeth
    rect(829, 430, 15, 20, (255, 252, 244))
    ellipse(758, 416, 20, 13, (248, 160, 150))
    ellipse(898, 416, 20, 13, (248, 160, 150))
    # one paw raised in triumph, holding a cookie
    line(892, 452, 952, 372, 46, INK)
    line(892, 452, 952, 372, 33, GREY)
    cookie(962, 338, 36)
    # the loot sack, hugged tight, overflowing with cookies
    opoly([(700, 470), (792, 452), (812, 560), (716, 566)], (168, 116, 66), 7)
    ellipse(748, 462, 52, 20, (140, 94, 50))
    cookie(716, 448, 28)
    cookie(762, 438, 30)
    cookie(742, 412, 26)
    line(768, 486, 716, 512, 44, INK)                    # hugging arm
    line(768, 486, 716, 512, 31, GREY)
    ellipse(708, 514, 20, 17, DGREY)
    # crumbs and a dropped cookie on the counter
    cookie(936, 540, 24)
    for cx, cy in ((660, 566), (706, 572), (880, 574), (968, 566), (620, 574)):
        ellipse(cx, cy, 7, 5, (190, 130, 70))
    # sparkles of pure joy
    for sx, sy, sr in ((520, 300, 18), (700, 250, 14), (958, 220, 16),
                       (470, 430, 12)):
        star(sx, sy, sr, (255, 196, 64))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = r0 + CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, px):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    px = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    n = write_png(path, px)
    assert n <= 1048576, n
    print("wrote %s %dx%d %d bytes" % (path, W, H, n))


if __name__ == "__main__":
    main()
