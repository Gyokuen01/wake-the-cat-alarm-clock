#!/usr/bin/env python3
"""World's worst alarm clock vs an impossibly sleepy orange cat.

Stdlib-only cartoon renderer: shapes are rasterised at 2x and box-downscaled,
so the PNG is byte-identical on every run and needs no third-party packages.
No text, letters or numbers appear anywhere in the picture.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS

INK = (59, 42, 32)
WALL_TOP = (255, 236, 205)
WALL_BOT = (255, 214, 170)
FLOOR = (196, 116, 84)
RUG = (244, 162, 97)
SUN = (255, 197, 61)
SKY = (168, 218, 234)
TEAL = (42, 157, 143)
TEAL_D = (33, 125, 114)
CREAM = (255, 248, 231)
RED = (230, 57, 70)
RED_D = (193, 39, 53)
GOLD = (255, 197, 61)
GOLD_D = (232, 163, 35)
ORANGE = (245, 158, 66)
ORANGE_D = (217, 122, 38)
ORANGE_L = (255, 190, 110)
PINK = (244, 143, 177)
BLUE = (96, 180, 232)
WHITE = (255, 255, 255)

canvas = [bytearray(CW * 3) for _ in range(CH)]


def put_row(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    row = canvas[y]
    row[x0 * 3:(x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def fill_poly(pts, col):
    """Scanline polygon fill; pts in 1024-space."""
    sp = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in sp]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(sp)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = sp[i]
            bx, by = sp[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            put_row(y, int(xs[i]), int(xs[i + 1]), col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for dy in range(-int(ry * SS), int(ry * SS) + 1):
            t = dy / (ry * SS)
            if abs(t) >= 1:
                continue
            half = rx * SS * math.sqrt(1 - t * t)
            put_row(int(cy * SS) + dy, int(cx * SS - half), int(cx * SS + half), col)
        return
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                    cy + ex * math.sin(rot) + ey * math.cos(rot)))
    fill_poly(pts, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def disc_outline(cx, cy, r, col, edge=INK, w=7):
    circle(cx, cy, r + w / 2, edge)
    circle(cx, cy, r - w / 2, col)


def ellipse_outline(cx, cy, rx, ry, col, edge=INK, w=7, rot=0.0):
    ellipse(cx, cy, rx + w / 2, ry + w / 2, edge, rot)
    ellipse(cx, cy, rx - w / 2, ry - w / 2, col, rot)


def line(x0, y0, x1, y1, col, w=8):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist * SS / 2.5))  # dense stamps: smooth thick strokes
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)


def polyline(pts, col, w=8, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for i in range(len(seq) - 1):
        line(seq[i][0], seq[i][1], seq[i + 1][0], seq[i + 1][1], col, w)


def arc(cx, cy, r, a0, a1, col, w=8, ry=None):
    ry = r if ry is None else ry
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    polyline(pts, col, w)


def blob(ctrl, col, edge=None, w=8):
    """Closed Catmull-Rom spline through control points."""
    pts = []
    n = len(ctrl)
    for i in range(n):
        p0, p1 = ctrl[(i - 1) % n], ctrl[i]
        p2, p3 = ctrl[(i + 1) % n], ctrl[(i + 2) % n]
        for j in range(14):
            t = j / 14
            t2, t3 = t * t, t * t * t
            pts.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    fill_poly(pts, col)
    if edge:
        polyline(pts, edge, w, closed=True)
    return pts


def rrect(x0, y0, x1, y1, r, col, edge=None, w=8):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for i in range(9):
            a = a0 + (math.pi / 2) * i / 8
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    fill_poly(pts, col)
    if edge:
        polyline(pts, edge, w, closed=True)


def drop(cx, cy, s, col=BLUE):
    blob([(cx, cy - s), (cx + s * 0.62, cy + s * 0.25), (cx + s * 0.4, cy + s * 0.8),
          (cx - s * 0.4, cy + s * 0.8), (cx - s * 0.62, cy + s * 0.25)], col, INK, 5)
    circle(cx - s * 0.22, cy + s * 0.35, s * 0.16, WHITE)


def heart(cx, cy, s, col=PINK):
    blob([(cx, cy + s * 0.9), (cx - s, cy - s * 0.1), (cx - s * 0.55, cy - s * 0.85),
          (cx, cy - s * 0.3), (cx + s * 0.55, cy - s * 0.85), (cx + s, cy - s * 0.1)],
         col, INK, 5)


def background():
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        for yy in range(y * SS, (y + 1) * SS):
            put_row(yy, 0, CW - 1, col)
    # window with a rising sun, top-left
    rrect(56, 64, 300, 360, 110, SKY, INK, 9)
    circle(150, 300, 62, SUN)
    disc_outline(150, 300, 62, SUN, INK, 6)
    for a in (0.5, 1.1, 1.7, 2.3, 2.9):
        line(150 + 78 * math.cos(a + math.pi), 300 + 78 * math.sin(a + math.pi),
             150 + 104 * math.cos(a + math.pi), 300 + 104 * math.sin(a + math.pi), GOLD_D, 9)
    ellipse(228, 150, 52, 24, WHITE)
    ellipse(258, 138, 38, 20, WHITE)
    line(178, 70, 178, 354, INK, 7)
    line(62, 214, 294, 214, INK, 7)
    # floor + rug
    fill_poly([(0, 838), (1024, 838), (1024, 1024), (0, 1024)], FLOOR)
    line(0, 838, 1024, 838, INK, 7)
    ellipse_outline(512, 930, 430, 78, RUG, INK, 7)
    ellipse(512, 930, 330, 54, (250, 190, 130))
    ellipse(512, 930, 220, 34, RUG)


def bed():
    # pillow the cat's head rests on
    blob([(660, 492), (796, 462), (900, 494), (912, 562), (840, 602),
          (712, 598), (648, 552)], WHITE, INK, 8)
    # mattress / blanket
    rrect(84, 648, 940, 836, 46, TEAL, INK, 9)
    rrect(84, 648, 940, 704, 46, TEAL_D)
    line(96, 704, 928, 704, INK, 6)
    for x in range(170, 920, 118):
        circle(x, 778, 13, (255, 214, 120))
        circle(x + 40, 778, 7, CREAM)
    # bed legs
    line(140, 836, 130, 880, INK, 14)
    line(884, 836, 894, 880, INK, 14)


def clock():
    cx, cy, r = 420, 578, 196
    # stubby legs, braced and trembling
    line(cx - 118, cy + 168, cx - 158, cy + 238, INK, 20)
    line(cx + 118, cy + 168, cx + 162, cy + 238, INK, 20)
    ellipse_outline(cx - 166, cy + 244, 42, 17, RED_D, INK, 6)
    ellipse_outline(cx + 172, cy + 244, 42, 17, RED_D, INK, 6)
    # body + face (bells are drawn later, poking out in front of the cat)
    disc_outline(cx, cy, r, RED, INK, 10)
    disc_outline(cx, cy, r - 38, CREAM, INK, 7)
    # hour dots only -- no numerals, no text
    for i in range(12):
        a = 2 * math.pi * i / 12
        big = i % 3 == 0
        circle(cx + (r - 62) * math.sin(a), cy - (r - 62) * math.cos(a),
               11 if big else 6, RED_D if big else INK)
    # hands flung wide in panic
    line(cx, cy, cx - 66, cy - 96, INK, 15)
    line(cx, cy, cx + 104, cy - 44, INK, 11)
    disc_outline(cx, cy, 15, GOLD, INK, 5)
    # bulging eyes staring up at the cat
    for ex in (cx - 66, cx + 58):
        ellipse_outline(ex, cy - 44, 34, 42, WHITE, INK, 7)
        circle(ex + 10, cy - 66, 13, INK)
        circle(ex + 15, cy - 71, 4, WHITE)
    # raised brows
    arc(cx - 66, cy - 90, 36, math.pi * 1.12, math.pi * 1.88, INK, 9, ry=22)
    arc(cx + 58, cy - 90, 36, math.pi * 1.12, math.pi * 1.88, INK, 9, ry=22)
    # screaming open mouth
    ellipse_outline(cx, cy + 92, 52, 62, (122, 32, 44), INK, 8)
    ellipse(cx, cy + 122, 34, 26, PINK)
    rrect(cx - 40, cy + 38, cx + 40, cy + 62, 10, WHITE, INK, 5)
    # flushed cheeks
    ellipse(cx - 112, cy + 44, 30, 18, (255, 170, 160))
    ellipse(cx + 112, cy + 44, 30, 18, (255, 170, 160))
    # one arm waving for help, one gripping a megaphone aimed at the cat
    line(cx - 178, cy + 30, cx - 262, cy - 66, INK, 17)
    for a in (-0.9, -0.35, 0.2):
        line(cx - 262, cy - 66, cx - 262 + 44 * math.sin(a), cy - 66 - 44 * math.cos(a), INK, 11)
    disc_outline(cx - 262, cy - 66, 24, WHITE, INK, 6)
    # right arm flailing down toward the floor drum it already gave up on
    line(cx + 178, cy + 44, cx + 268, cy + 128, INK, 17)
    for a in (-0.2, 0.35, 0.9):
        line(cx + 268, cy + 128, cx + 268 + 42 * math.sin(a), cy + 128 + 42 * math.cos(a), INK, 11)
    disc_outline(cx + 268, cy + 128, 24, WHITE, INK, 6)


def bells():
    """Twin gold bells poking out either side of the cat, ringing themselves
    hoarse: one is cracked, the hammer is a blur, sweat flies everywhere."""
    cx, cy = 420, 578
    for bx, tilt in ((cx - 186, -0.55), (cx + 186, 0.55)):
        line(cx + (bx - cx) * 0.62, cy - 138, bx, cy - 182, INK, 14)
        ellipse_outline(bx, cy - 198, 74, 52, GOLD, INK, 8, rot=tilt)
        ellipse(bx - 24, cy - 216, 26, 13, (255, 226, 140), rot=tilt)
        disc_outline(bx, cy - 188, 12, GOLD_D, INK, 5)
    # crack zig-zagging down the right bell
    polyline([(cx + 228, cy - 238), (cx + 206, cy - 210), (cx + 234, cy - 190),
              (cx + 212, cy - 164)], INK, 6)
    # ringing arcs bursting outward, clear of the cat's head
    for rr in (104, 138):
        arc(cx - 186, cy - 198, rr, math.pi * 0.95, math.pi * 1.5, RED_D, 11)
        arc(cx + 186, cy - 198, rr, -math.pi * 0.5, math.pi * 0.02, RED_D, 11)
    # wind-up key spinning uselessly on its side
    line(cx + 196, cy + 96, cx + 238, cy + 96, INK, 13)
    ellipse_outline(cx + 262, cy + 70, 26, 34, GOLD, INK, 7, rot=0.5)
    ellipse_outline(cx + 262, cy + 122, 26, 34, GOLD, INK, 7, rot=-0.5)
    arc(cx + 238, cy + 96, 62, -0.7, 0.7, RED_D, 8)
    # sweat flying off the poor thing
    drop(cx - 300, cy - 70, 26)
    drop(cx - 322, cy + 34, 20)
    drop(cx - 238, cy + 168, 18)


def cat():
    # tail hanging down the left, tip twitching in its sleep
    polyline([(268, 330), (196, 420), (178, 540), (214, 640)], ORANGE, 62)
    polyline([(268, 330), (196, 420), (178, 540), (214, 640)], INK, 70)
    polyline([(268, 330), (196, 420), (178, 540), (214, 640)], ORANGE, 54)
    for tx, ty in ((196, 452), (184, 540), (202, 612)):
        line(tx - 24, ty, tx + 24, ty + 10, ORANGE_D, 13)
    circle(214, 648, 30, ORANGE_L)
    # great draped body over the top of the clock, like a living blanket
    blob([(300, 356), (330, 238), (470, 168), (640, 176), (770, 252),
          (806, 372), (720, 452), (540, 478), (380, 452), (292, 424)],
         ORANGE, INK, 9)
    # back stripes
    for sx, sy, ln in ((420, 302, 50), (530, 280, 58), (636, 294, 52)):
        arc(sx, sy - ln, ln, math.pi * 0.18, math.pi * 0.82, ORANGE_D, 15, ry=ln * 0.72)
    # hind paw kicked up in the air, utterly unbothered
    line(352, 300, 268, 196, INK, 66)
    line(352, 300, 268, 196, ORANGE, 52)
    ellipse_outline(252, 172, 52, 62, ORANGE, INK, 8, rot=-0.5)
    ellipse(252, 182, 24, 30, PINK, rot=-0.5)
    for dx, dy in ((-34, -34), (0, -46), (34, -34)):
        circle(252 + dx, 172 + dy, 13, PINK)
    # front paw dangling right over the clock's face, muffling everything
    line(560, 440, 540, 586, INK, 72)
    line(560, 440, 540, 586, ORANGE, 58)
    ellipse_outline(538, 622, 48, 56, ORANGE, INK, 8)
    for dx in (-26, 0, 26):
        line(538 + dx, 652, 538 + dx, 628, INK, 6)
    ellipse(538, 612, 20, 24, PINK)
    # head resting sideways on the pillow
    hx, hy = 782, 392
    for ex, tilt in ((hx - 92, -0.35), (hx + 78, 0.4)):
        fill_poly([(ex - 44, hy - 78), (ex + 6, hy - 168), (ex + 52, hy - 66)], ORANGE)
        polyline([(ex - 44, hy - 78), (ex + 6, hy - 168), (ex + 52, hy - 66)], INK, 8, closed=True)
        fill_poly([(ex - 20, hy - 84), (ex + 4, hy - 132), (ex + 28, hy - 78)], PINK)
    disc_outline(hx, hy, 132, ORANGE, INK, 9)
    # forehead stripes
    for dx in (-44, 0, 44):
        line(hx + dx, hy - 126, hx + dx, hy - 88, ORANGE_D, 13)
    # cream muzzle, blissful closed eyes
    ellipse(hx + 6, hy + 62, 76, 52, CREAM)
    arc(hx - 56, hy - 6, 34, math.pi * 0.12, math.pi * 0.88, INK, 10, ry=26)
    arc(hx + 66, hy - 6, 34, math.pi * 0.12, math.pi * 0.88, INK, 10, ry=26)
    # nose + tiny contented mouth, tongue poking out
    fill_poly([(hx - 16, hy + 34), (hx + 24, hy + 34), (hx + 4, hy + 56)], PINK)
    polyline([(hx - 16, hy + 34), (hx + 24, hy + 34), (hx + 4, hy + 56)], INK, 5, closed=True)
    arc(hx - 14, hy + 56, 20, 0.1, math.pi * 0.85, INK, 7, ry=15)
    arc(hx + 26, hy + 56, 20, math.pi * 0.15, math.pi * 0.95, INK, 7, ry=15)
    ellipse_outline(hx + 8, hy + 88, 17, 24, PINK, INK, 5)
    # whiskers, perfectly still
    for sgn in (-1, 1):
        for dy, tilt in ((-6, -14), (14, 2), (34, 18)):
            line(hx + sgn * 62, hy + 44 + dy, hx + sgn * 152, hy + 44 + dy + tilt, INK, 5)
    # cheek blush + drool bubble at the corner of the mouth
    ellipse(hx - 88, hy + 44, 26, 16, (255, 170, 160))
    ellipse(hx + 100, hy + 44, 26, 16, (255, 170, 160))
    disc_outline(hx + 66, hy + 96, 21, (196, 230, 248), INK, 5)
    circle(hx + 58, hy + 88, 6, WHITE)
    # snore bubbles drifting up, growing -- sleep, visualised without letters
    for bx, by, br in ((918, 300, 17), (946, 238, 26), (962, 158, 38)):
        disc_outline(bx, by, br, (214, 238, 250), INK, 5)
        circle(bx - br // 3, by - br // 3, max(4, br // 4), WHITE)


def props():
    # yesterday's failed weapons, abandoned on the floor
    # tipped coffee cup, puddle spreading
    ellipse(176, 934, 78, 17, (122, 72, 44))
    fill_poly([(138, 892), (204, 884), (212, 926), (148, 932)], WHITE)
    polyline([(138, 892), (204, 884), (212, 926), (148, 932)], INK, 6, closed=True)
    line(142, 904, 208, 897, RED, 10)
    arc(222, 906, 18, -1.2, 1.2, INK, 7)
    # a drum with one snapped stick, both abandoned on the rug
    ellipse_outline(856, 908, 66, 24, CREAM, INK, 7)
    fill_poly([(790, 908), (922, 908), (914, 956), (798, 956)], RED)
    polyline([(790, 908), (798, 956), (914, 956), (922, 908)], INK, 6)
    line(806, 940, 722, 962, INK, 9)
    circle(716, 963, 12, GOLD)
    line(900, 946, 952, 930, INK, 9)
    line(964, 924, 988, 906, INK, 9)
    # a feather that tickled nothing
    blob([(330, 946), (392, 902), (446, 896), (404, 940), (352, 962)], SKY, INK, 6)
    line(338, 952, 440, 900, INK, 5)


def downscale_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        top, bot = canvas[2 * y], canvas[2 * y + 1]
        for x in range(W):
            i = 6 * x
            raw += bytes(((top[i] + top[i + 3] + bot[i] + bot[i + 3]) // 4,
                          (top[i + 1] + top[i + 4] + bot[i + 1] + bot[i + 4]) // 4,
                          (top[i + 2] + top[i + 5] + bot[i + 2] + bot[i + 5]) // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    background()
    bed()
    clock()
    cat()
    bells()
    props()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    if len(sys.argv) > 1:
        out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(downscale_png())


if __name__ == "__main__":
    main()
