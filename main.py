#!/usr/bin/env python3
"""Cutest Dog Picture Showdown V3 — Corgi Puppy in Autumn Leaves.

Draws one 1024x1024 PNG of a corgi puppy sitting in a pile of autumn
leaves, procedurally, with the Python standard library only (struct +
zlib for the PNG encoder). Fully deterministic: every run produces the
same bytes. Writes to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
RNG = random.Random(20261201)

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 228, 182)
CREAM_BOT = (255, 198, 142)
GOLD = (232, 178, 84)
ROSE = (238, 150, 128)
BROWN_GROUND = (172, 112, 62)
BROWN_DARK = (140, 86, 44)
LEAF_RED = (214, 74, 52)
LEAF_ORANGE = (238, 122, 48)
LEAF_GOLD = (244, 178, 58)
LEAF_BROWN = (178, 96, 44)
CORGI = (226, 138, 62)
CORGI_DARK = (198, 110, 44)
CORGI_LIGHT = (246, 178, 104)
WHITE = (255, 250, 240)
CREAM = (252, 238, 214)
PINK = (244, 150, 150)
PINK_DARK = (214, 110, 110)
DARK = (52, 36, 26)
NOSE = (64, 40, 30)

buf = bytearray(W * H * 3)


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def put(x, y, color, alpha=1.0):
    """Blend one pixel."""
    if x < 0 or x >= W or y < 0 or y >= H:
        return
    i = (y * W + x) * 3
    if alpha >= 1.0:
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]
    else:
        a = alpha
        buf[i] = int(color[0] * a + buf[i] * (1.0 - a))
        buf[i + 1] = int(color[1] * a + buf[i + 1] * (1.0 - a))
        buf[i + 2] = int(color[2] * a + buf[i + 2] * (1.0 - a))


def fill_ellipse(cx, cy, rx, ry, color, alpha=1.0):
    """Filled ellipse via row scanlines."""
    if rx <= 0 or ry <= 0:
        return
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry) + 1)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        t = 1.0 - dy * dy
        if t <= 0.0:
            continue
        dx = rx * math.sqrt(t)
        x0 = max(0, int(cx - dx))
        x1 = min(W - 1, int(cx + dx))
        i = (y * W + x0) * 3
        if alpha >= 1.0:
            r, g, b = color
            for x in range(x0, x1 + 1):
                buf[i] = r
                buf[i + 1] = g
                buf[i + 2] = b
                i += 3
        else:
            for x in range(x0, x1 + 1):
                put(x, y, color, alpha)


def fill_circle(cx, cy, r, color, alpha=1.0):
    fill_ellipse(cx, cy, r, r, color, alpha)


def fill_poly(points, color, alpha=1.0):
    """Filled polygon via scanline edge intersection."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)) + 1)
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for k in range(n):
            x1, y1p = points[k]
            x2, y2p = points[(k + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[j]))
            xb = min(W - 1, int(xs[j + 1]))
            for x in range(xa, xb + 1):
                put(x, y, color, alpha)


def thick_line(x1, y1, x2, y2, width, color, alpha=1.0):
    """Line drawn as stamped circles."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, width * 0.4)))
    r = width / 2.0
    for s in range(steps + 1):
        t = s / steps
        fill_circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    """Elliptical arc (angles in radians) as stamped circles."""
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 6.0))
    r = width / 2.0
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        fill_circle(cx + rx * math.cos(a), cy + ry * math.sin(a), r, color, alpha)


def lerp(c1, c2, t):
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


# ---------------------------------------------------------------- background
def draw_background():
    for y in range(H):
        t = y / (H - 1)
        c = lerp(CREAM_TOP, CREAM_BOT, t)
        i = y * W * 3
        buf[i:i + W * 3] = bytes(c) * W
    # warm sun glow, upper left
    fill_ellipse(300, 210, 420, 330, (255, 240, 205), 0.45)
    fill_ellipse(300, 210, 260, 200, (255, 246, 220), 0.5)
    # soft bokeh dots, seeded
    bokeh = [
        (150, 300, 46, GOLD, 0.35), (880, 260, 60, ROSE, 0.30),
        (940, 520, 38, GOLD, 0.35), (90, 560, 52, ROSE, 0.28),
        (820, 120, 30, GOLD, 0.35), (210, 90, 26, ROSE, 0.30),
        (700, 640, 34, GOLD, 0.28), (330, 700, 28, ROSE, 0.25),
    ]
    for (x, y, r, col, a) in bokeh:
        fill_circle(x, y, r, col, a * 0.55)


def draw_ground():
    # leaf-pile mound the puppy sits in
    fill_ellipse(512, 1060, 620, 300, BROWN_GROUND)
    fill_ellipse(512, 1040, 560, 250, (188, 128, 72))
    fill_ellipse(512, 1010, 470, 200, (204, 144, 84))
    # soft shadow under the puppy
    fill_ellipse(512, 930, 300, 52, (90, 52, 24), 0.35)


# ---------------------------------------------------------------- leaves
def draw_leaf(cx, cy, size, angle, color):
    """Simple 5-lobed autumn leaf, rotated by angle (radians)."""
    pts = []
    # broader lobes so the leaf reads as a maple leaf, not a star
    for k in range(10):
        a = angle + k * math.pi / 5.0 - math.pi / 2.0
        r = size if k % 2 == 0 else size * 0.62
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    fill_poly(pts, color)
    # centre vein
    vx = cx + math.cos(angle - math.pi / 2.0) * size * 0.8
    vy = cy + math.sin(angle - math.pi / 2.0) * size * 0.8
    thick_line(cx, cy, vx, vy, max(2.0, size * 0.08), (120, 60, 30), 0.7)
    # stem sticking out past the base
    sx = cx - math.cos(angle - math.pi / 2.0) * size * 0.5
    sy = cy - math.sin(angle - math.pi / 2.0) * size * 0.5
    tx = cx - math.cos(angle - math.pi / 2.0) * size * 1.05
    ty = cy - math.sin(angle - math.pi / 2.0) * size * 1.05
    thick_line(sx, sy, tx, ty, max(2.0, size * 0.07), (120, 60, 30), 0.8)


def draw_leaves():
    palette = [LEAF_RED, LEAF_ORANGE, LEAF_GOLD, LEAF_BROWN, (228, 150, 60)]
    # floating leaves in the air
    for _ in range(14):
        x = RNG.uniform(60, 964)
        y = RNG.uniform(60, 640)
        s = RNG.uniform(16, 34)
        a = RNG.uniform(0, math.pi * 2)
        draw_leaf(x, y, s, a, RNG.choice(palette))
    # dense pile leaves along the mound
    for _ in range(70):
        x = RNG.uniform(40, 984)
        y = RNG.uniform(830, 1010)
        s = RNG.uniform(14, 30)
        a = RNG.uniform(0, math.pi * 2)
        draw_leaf(x, y, s, a, RNG.choice(palette))


# ---------------------------------------------------------------- corgi
def draw_ears():
    # left ear (outer orange, inner pink)
    fill_poly([(316, 348), (330, 158), (452, 300), (430, 380)], CORGI)
    fill_poly([(344, 318), (350, 196), (424, 296), (408, 348)], PINK)
    # right ear
    fill_poly([(708, 348), (694, 158), (572, 300), (594, 380)], CORGI)
    fill_poly([(680, 318), (674, 196), (600, 296), (616, 348)], PINK)
    # ear tip shading
    fill_poly([(330, 158), (360, 210), (330, 240), (318, 200)], CORGI_DARK, 0.35)
    fill_poly([(694, 158), (664, 210), (694, 240), (706, 200)], CORGI_DARK, 0.35)


def draw_head():
    # head base
    fill_ellipse(512, 470, 238, 208, CORGI)
    # forehead shading / cheek fluff
    fill_ellipse(512, 430, 210, 170, CORGI_LIGHT, 0.35)
    # white blaze down the forehead
    fill_poly([(512, 268), (540, 330), (528, 430), (496, 430), (484, 330)], WHITE)
    # white muzzle
    fill_ellipse(512, 566, 152, 96, CREAM)
    fill_ellipse(512, 556, 132, 78, WHITE)


def draw_face():
    # eyes: big, dark, looking at camera
    for ex in (420, 604):
        fill_circle(ex, 452, 36, DARK)
        fill_circle(ex, 452, 30, (28, 20, 14))
        fill_circle(ex - 11, 440, 11, WHITE)
        fill_circle(ex + 9, 464, 5, WHITE, 0.9)
    # happy eyebrow arcs
    arc(420, 446, 44, 30, math.pi * 1.15, math.pi * 1.85, 7, CORGI_DARK, 0.8)
    arc(604, 446, 44, 30, math.pi * 1.15, math.pi * 1.85, 7, CORGI_DARK, 0.8)
    # blush
    fill_ellipse(362, 548, 34, 20, PINK, 0.55)
    fill_ellipse(662, 548, 34, 20, PINK, 0.55)
    # nose
    fill_ellipse(512, 540, 44, 30, NOSE)
    fill_ellipse(500, 532, 12, 8, (255, 255, 255), 0.55)
    # smile: two arcs under the nose
    arc(486, 566, 26, 22, math.pi * 0.15, math.pi * 0.85, 6, DARK)
    arc(538, 566, 26, 22, math.pi * 0.15, math.pi * 0.85, 6, DARK)
    # chin line
    thick_line(512, 568, 512, 596, 5, DARK, 0.85)
    # tongue peeking out, happy puppy
    fill_ellipse(512, 616, 26, 20, PINK_DARK)
    fill_ellipse(512, 612, 20, 14, (246, 130, 130))


def draw_body():
    # sitting body
    fill_ellipse(512, 812, 262, 152, CORGI)
    fill_ellipse(512, 800, 228, 128, CORGI_LIGHT, 0.3)
    # white chest
    fill_ellipse(512, 812, 128, 118, CREAM)
    fill_ellipse(512, 800, 104, 96, WHITE)
    # front paws
    fill_ellipse(424, 922, 76, 46, WHITE)
    fill_ellipse(600, 922, 76, 46, WHITE)
    # toe lines
    for px in (424, 600):
        thick_line(px - 22, 906, px - 22, 946, 4, (190, 170, 150), 0.8)
        thick_line(px + 22, 906, px + 22, 946, 4, (190, 170, 150), 0.8)


def draw_leaf_on_head():
    # one little leaf resting on the puppy's head, the story prop —
    # big enough to read clearly, tilted on the crown between the ears
    draw_leaf(586, 292, 36, 0.5, LEAF_RED)
    draw_leaf(586, 292, 25, 0.5, LEAF_GOLD)


# ---------------------------------------------------------------- PNG encode
def write_png(path, width, height, data):
    raw = bytearray()
    row = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += data[y * row:(y + 1) * row]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, payload):
        c = struct.pack(">I", len(payload)) + kind + payload
        c += struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
        return c

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    draw_background()
    draw_ground()
    draw_leaves()
    draw_body()
    draw_ears()
    draw_head()
    draw_face()
    draw_leaf_on_head()
    # a few leaves in front of the paws, puppy buried in the pile
    for _ in range(10):
        x = RNG.uniform(120, 904)
        y = RNG.uniform(920, 1000)
        draw_leaf(x, y, RNG.uniform(14, 26),
                  RNG.uniform(0, math.pi * 2),
                  RNG.choice([LEAF_RED, LEAF_ORANGE, LEAF_GOLD, LEAF_BROWN]))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, W, H, buf)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
