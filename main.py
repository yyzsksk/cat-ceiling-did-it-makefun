#!/usr/bin/env python3
"""The Ceiling Did It.

A raincoated cat, umbrella up indoors, points accusingly at a ceiling
drip while a toppled mug, a coffee spill and a trail of brown pawprints
tell the real story.  Pure standard library: the picture is drawn with
scanline shapes at twice size, averaged down for antialiasing, and
written as a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024
SW = W * SS
px = bytearray(SW * SW * 3)


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (0, 2, 4))


def put(x, y, col):
    if 0 <= x < SW and 0 <= y < SW:
        i = (y * SW + x) * 3
        px[i:i + 3] = bytes(col)


def span(y, x0, x1, col):
    a = max(0, int(round(x0 * SS)))
    b = min(SW - 1, int(round(x1 * SS)))
    if b < a:
        return
    row = bytes(col) * (b - a + 1)
    for yy in range(int(round(y * SS)), int(round(y * SS)) + SS):
        if 0 <= yy < SW:
            i = (yy * SW + a) * 3
            px[i:i + len(row)] = row


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, cx - dx, cx + dx, col)


def polygon(points, col):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, nodes[i], nodes[i + 1], col)


def disc(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def line(x1, y1, x2, y2, width, col):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col)


def polyline(points, width, col):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, col)


def bezier(p0, p1, p2, p3, width, col):
    pts = []
    for i in range(41):
        t = i / 40
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    polyline(pts, width, col)


def blob(cx, cy, rx, ry, wobbles, col):
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        k = 1 + sum(amp * math.sin(freq * a + phase)
                    for amp, freq, phase in wobbles)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    polygon(pts, col)


def arc(cx, cy, rx, ry, a0, a1, width, col):
    pts = []
    steps = 48
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, col)


# ---------------------------------------------------------------- palette
WALL_TOP = C("f9ecd2")
WALL_BOT = C("ecd3a8")
CEILING = C("fdf6e3")
FLOOR = C("b5794a")
FLOOR_D = C("9a6138")
RUG = C("2e7d7b")
RUG_D = C("256664")
FUR = C("8d929e")
FUR_D = C("6e7480")
FUR_L = C("c9ccd2")
CREAM = C("fdf3e0")
PINK = C("f2a0a8")
COAT = C("f4b41a")
COAT_D = C("d9960d")
COAT_L = C("ffc93c")
TEAL = C("1f8a8c")
TEAL_D = C("166b6e")
RED = C("d64541")
RED_D = C("b03330")
COFFEE = C("5b3418")
COFFEE_L = C("7d4a22")
INK = C("33302c")
BLUE = C("5aa9e6")
WHITE = C("ffffff")


def background():
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        span(y, 0, W, col)
    rect(0, 0, W, 96, CEILING)
    rect(0, 92, W, 100, C("e3c896"))
    # floor boards
    rect(0, 768, W, H, FLOOR)
    rect(0, 768, W, 778, FLOOR_D)
    for i, y in enumerate((824, 884, 948)):
        rect(0, y, W, y + 5, FLOOR_D)
    for x in (140, 430, 720):
        line(x, 778, x - 60, H, 5, FLOOR_D)
    # crooked picture of a fish, knocked askew by *someone*
    cx, cy, ang = 128, 300, -0.14
    def rot(x, y):
        return (cx + x * math.cos(ang) - y * math.sin(ang),
                cy + x * math.sin(ang) + y * math.cos(ang))
    polygon([rot(-78, -96), rot(78, -96), rot(78, 96), rot(-78, 96)],
            C("8a5a33"))
    polygon([rot(-62, -80), rot(62, -80), rot(62, 80), rot(-62, 80)],
            C("bfe3ea"))
    fx, fy = rot(-8, 0)
    ellipse(fx, fy, 38, 20, C("f08c3c"))
    polygon([rot(24, 0), rot(52, -22), rot(52, 22)], C("f08c3c"))
    ex, ey = rot(-30, -6)
    disc(ex, ey, 5, INK)
    # rug
    ellipse(512, 902, 470, 104, RUG_D)
    ellipse(512, 894, 452, 96, RUG)
    ellipse(512, 894, 392, 76, C("35908d"))


def ceiling_leak():
    # jagged crack, top right
    crack = [(800, 16), (838, 34), (862, 20), (900, 48), (922, 32),
             (954, 56), (992, 42)]
    blob(908, 52, 58, 24, [(0.16, 3, 0.7), (0.10, 5, 2.1)], C("e8d9b8"))
    polyline(crack, 6, C("8a7a5c"))
    polyline([(900, 48), (914, 78), (906, 104)], 5, C("8a7a5c"))
    polyline([(862, 20), (850, 52), (858, 76)], 5, C("8a7a5c"))
    # falling blue droplets, clearly *water*, your honour
    for x, y, s in ((910, 168, 1.0), (910, 300, 0.85), (910, 438, 0.7),
                    (910, 580, 0.58)):
        polygon([(x, y - 26 * s), (x - 13 * s, y + 8 * s),
                 (x + 13 * s, y + 8 * s)], BLUE)
        ellipse(x, y + 8 * s, 13 * s, 14 * s, BLUE)
        disc(x - 4 * s, y + 4 * s, 4 * s, WHITE)
    # bucket catching the drip, far right
    polygon([(856, 806), (972, 806), (952, 934), (876, 934)], C("7fb2d9"))
    polygon([(856, 806), (972, 806), (966, 842), (862, 842)], C("a8cdea"))
    ellipse(914, 808, 58, 13, C("cfe7f7"))
    ellipse(914, 808, 44, 9, BLUE)
    arc(914, 806, 58, 52, math.pi, 2 * math.pi, 7, C("5b8db8"))


def umbrella():
    # canopy, tilted, held indoors for no reason at all
    cx, cy = 330, 218
    pts = []
    for i in range(49):
        a = math.pi + math.pi * i / 48
        pts.append((cx + 292 * math.cos(a), cy + 128 * math.sin(a)))
    # scalloped lower edge back across
    for i in range(24, -1, -1):
        x = cx - 292 + 584 * i / 24
        pts.append((x, cy + 16 * abs(math.sin(i * math.pi / 2))))
    polygon(pts, TEAL)
    # panels
    for dx in (-196, -98, 0, 98, 196):
        bezier((cx, cy - 128), (cx + dx * 0.55, cy - 92),
               (cx + dx * 0.9, cy - 40), (cx + dx, cy + 2), 5, TEAL_D)
    line(cx, cy - 128, cx, cy - 164, 9, INK)
    disc(cx, cy - 168, 11, RED)
    # shaft down beside the head to the paw
    line(cx, cy - 40, 238, 700, 11, C("6b4a2a"))
    arc(238, 716, 26, 30, 0, math.pi, 11, C("6b4a2a"))
    # droplets beading on the canopy
    for x, y in ((150, 196), (238, 142), (452, 140), (528, 198)):
        disc(x, y, 7, BLUE)
        disc(x - 2, y - 2, 2.5, WHITE)


def cat():
    # tail wrapped round the front of the boots, tip dipped in coffee
    bezier((566, 792), (668, 846), (650, 946), (512, 958), 46, FUR)
    for x, y in ((632, 872), (622, 916), (574, 944)):
        line(x - 20, y - 12, x + 14, y + 18, 13, FUR_D)
    ellipse(508, 958, 32, 22, COFFEE)
    # raincoat body
    blob(428, 706, 196, 188, [(0.03, 3, 1.0)], COAT_D)
    blob(428, 698, 188, 182, [(0.03, 3, 1.0)], COAT)
    polygon([(428, 540), (330, 856), (526, 856)], COAT)
    ellipse(428, 856, 150, 34, COAT)
    # coat shading and centre seam
    bezier((428, 566), (420, 680), (420, 780), (428, 862), 7, COAT_D)
    for y in (626, 696, 766):
        disc(428, y, 13, RED_D)
        disc(424, y - 4, 4, C("e88a86"))
    # pocket with a tiny fish sticking out
    polygon([(282, 788), (354, 788), (346, 852), (290, 852)], COAT_D)
    polygon([(282, 788), (354, 788), (352, 806), (284, 806)], COAT_L)
    ellipse(320, 782, 22, 12, C("f08c3c"))
    polygon([(336, 782), (356, 770), (356, 794)], C("f08c3c"))
    disc(308, 778, 3.5, INK)
    # coffee splatter on the hem: evidence
    for x, y, r in ((512, 828, 13), (540, 800, 8), (488, 852, 9),
                    (556, 842, 6)):
        disc(x, y, r, COFFEE)
    # raised accusing arm, pointing at the ceiling
    line(540, 640, 676, 486, 74, COAT)
    ellipse(566, 612, 44, 40, COAT_L)
    # paw with one very accusing toe
    disc(692, 466, 42, CREAM)
    # one toe aimed diagonally at the crack, the rest curled beside it
    line(714, 444, 772, 390, 30, CREAM)
    disc(776, 386, 17, CREAM)
    for dx, dy in ((-28, -20), (-4, -36), (22, -28)):
        disc(692 + dx, 466 + dy, 16, CREAM)
    for dx, dy in ((-16, -30), (8, -38)):
        line(692 + dx, 466 + dy, 692 + dx + 6, 466 + dy - 14, 5, FUR_D)
    # left sleeve out to the umbrella handle, paw stained brown
    line(306, 632, 246, 692, 70, COAT_D)
    line(306, 632, 246, 692, 58, COAT)
    line(262, 540, 238, 724, 11, C("6b4a2a"))
    disc(238, 706, 38, CREAM)
    ellipse(238, 726, 34, 22, COFFEE)
    for dx in (-18, 0, 18):
        line(238 + dx, 690, 238 + dx, 712, 5, FUR_D)
    # red rain boots
    for bx in (352, 472):
        polygon([(bx - 34, 856), (bx + 34, 856), (bx + 34, 916),
                 (bx + 62, 916), (bx + 62, 944), (bx - 34, 944)], RED)
        rect(bx - 34, 856, bx + 34, 878, RED_D)
        rect(bx - 34, 930, bx + 62, 944, RED_D)
    # hood behind the head
    ellipse(428, 420, 218, 196, COAT_D)
    ellipse(428, 412, 206, 186, COAT)
    # ears
    polygon([(292, 330), (262, 176), (392, 252)], FUR)
    polygon([(564, 330), (594, 176), (464, 252)], FUR)
    polygon([(300, 306), (284, 210), (366, 258)], PINK)
    polygon([(556, 306), (572, 210), (490, 258)], PINK)
    # head
    ellipse(428, 418, 192, 172, FUR)
    ellipse(428, 452, 168, 138, FUR_L)
    # forehead stripes
    for dx, tilt in ((-72, -12), (-26, -4), (26, 4), (72, 12)):
        line(428 + dx, 262, 428 + dx + tilt, 302, 14, FUR_D)
    # cheek stripes
    for sx, sgn in ((252, 1), (604, -1)):
        for dy in (-6, 26):
            line(sx, 448 + dy, sx + 52 * sgn, 458 + dy, 11, FUR_D)
    # muzzle
    ellipse(428, 512, 104, 66, CREAM)
    # huge innocent eyes, glancing up at the ceiling, away from the mug
    for ex in (356, 500):
        ellipse(ex, 416, 56, 66, WHITE)
        ellipse(ex + 22, 386, 34, 42, C("3f9e4d"))
        ellipse(ex + 27, 382, 17, 30, INK)
        disc(ex + 14, 364, 11, WHITE)
        disc(ex + 38, 398, 6, WHITE)
        arc(ex, 416, 56, 66, math.pi * 1.08, math.pi * 1.92, 8, INK)
    # raised brows
    arc(356, 330, 52, 30, math.pi * 1.15, math.pi * 1.85, 10, FUR_D)
    arc(500, 330, 52, 30, math.pi * 1.15, math.pi * 1.85, 10, FUR_D)
    # nose and a small, unbothered mouth
    polygon([(408, 492), (448, 492), (428, 516)], C("e56b7a"))
    bezier((428, 516), (428, 534), (404, 540), (392, 528), 7, INK)
    bezier((428, 516), (428, 534), (452, 540), (464, 528), 7, INK)
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -12), (2, 0), (20, 14)):
            line(428 + 74 * sgn, 500 + dy, 428 + 196 * sgn,
                 500 + dy + tilt, 5, C("ffffff"))
    # blush
    ellipse(306, 492, 30, 17, C("f4b8b0"))
    ellipse(550, 492, 30, 17, C("f4b8b0"))


def mug_and_spill():
    # the spill, spreading toward the cat
    blob(724, 902, 238, 58, [(0.10, 3, 0.4), (0.06, 5, 2.0)], COFFEE)
    blob(700, 894, 196, 44, [(0.08, 4, 1.2)], COFFEE_L)
    ellipse(640, 884, 92, 20, C("96683a"))
    for x, y, r in ((512, 918, 12), (548, 946, 8), (884, 946, 10),
                    (468, 896, 7)):
        disc(x, y, r, COFFEE)
    # toppled mug on its side, mouth facing the spill
    polygon([(706, 742), (858, 776), (842, 900), (692, 862)], RED)
    polygon([(706, 742), (858, 776), (852, 822), (700, 788)], RED_D)
    polygon([(700, 800), (850, 836), (846, 862), (698, 828)], CREAM)
    # handle, up in the air
    arc(842, 838, 58, 66, -math.pi * 0.55, math.pi * 0.75, 26, RED_D)
    arc(842, 838, 58, 66, -math.pi * 0.55, math.pi * 0.75, 15, RED)
    # open mouth of the mug with coffee still in it
    ellipse(700, 802, 40, 66, C("f7e8e4"))
    ellipse(700, 802, 30, 54, COFFEE)
    ellipse(692, 780, 16, 30, COFFEE_L)
    # coffee pouring lip
    bezier((676, 848), (648, 872), (632, 886), (618, 898), 20, COFFEE)
    # steam curls
    for x in (668, 724):
        bezier((x, 742), (x - 26, 700), (x + 26, 664), (x, 618),
               9, C("ffffff"))


def shadow(cx, cy, rx, ry):
    # soft dark ellipse drawn before its owner, using translucent steps
    for k in range(6, 0, -1):
        ellipse(cx, cy, rx * k / 6, ry * k / 6,
                C("8a5a33") if k % 2 else C("96683a"))


def pawprints():
    # brown pawprints leading from the spill to the boots: the evidence
    for x, y, s in ((656, 966, 1.0), (588, 984, 0.9)):
        ellipse(x, y, 17 * s, 13 * s, COFFEE)
        for dx, dy in ((-18, -12), (-6, -18), (7, -18), (18, -11)):
            disc(x + dx * s, y + dy * s, 6 * s, COFFEE)


def render():
    background()
    ceiling_leak()
    mug_and_spill()
    umbrella()
    cat()
    pawprints()


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += px[i]
                    acc[1] += px[i + 1]
                    acc[2] += px[i + 2]
            n = SS * SS
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    render()
    write_png("/output/entry.png")
