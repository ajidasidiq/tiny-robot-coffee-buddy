#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy - draws one square PNG (768x768) with stdlib only.

A cozy little robot holds a warm cup of coffee. Everything is drawn
procedurally with a tiny software rasterizer (zlib + struct for the PNG),
so the output is byte-identical on every run: fixed geometry, no random
numbers, no timestamps.
"""

import math
import os
import struct
import zlib

W = 768
H = 768

# ---------------------------------------------------------------- palette
CREAM_BG_TOP = (255, 233, 201)
CREAM_BG_BOT = (255, 214, 164)
SUN_GLOW = (255, 246, 222)
TABLE_TOP = (224, 162, 102)
TABLE_BOT = (180, 113, 58)
TABLE_EDGE = (146, 88, 44)
SHADOW = (90, 52, 28)
OUTLINE = (96, 66, 42)
ROBOT_CREAM = (255, 248, 234)
ROBOT_TEAL = (127, 191, 178)
ROBOT_TEAL_DARK = (95, 163, 150)
BELLY = (255, 243, 214)
CORAL = (255, 122, 89)
CORAL_DARK = (232, 94, 66)
CUP_WHITE = (255, 255, 253)
COFFEE = (107, 66, 38)
LATTE = (232, 195, 154)
BLUSH = (255, 179, 160)
EYE_DARK = (58, 46, 38)
GOLD = (255, 201, 77)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def blend(self, x, y, color, alpha):
        if alpha <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        if alpha > 1.0:
            alpha = 1.0
        i = (y * self.w + x) * 3
        inv = 1.0 - alpha
        self.px[i] = int(self.px[i] * inv + color[0] * alpha + 0.5)
        self.px[i + 1] = int(self.px[i + 1] * inv + color[1] * alpha + 0.5)
        self.px[i + 2] = int(self.px[i + 2] * inv + color[2] * alpha + 0.5)

    def fill(self, color):
        for i in range(0, len(self.px), 3):
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def vgrad(self, top, bot):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = tuple(int(top[k] + (bot[k] - top[k]) * t + 0.5) for k in range(3))
            base = y * self.w * 3
            for x in range(self.w):
                i = base + x * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def disc(self, cx, cy, r, color, alpha=1.0):
        x0 = max(0, int(cx - r - 1))
        x1 = min(self.w - 1, int(cx + r + 1))
        y0 = max(0, int(cy - r - 1))
        y1 = min(self.h - 1, int(cy + r + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                cov = r + 0.5 - d
                if cov <= 0:
                    continue
                self.blend(x, y, color, alpha * (1.0 if cov >= 1 else cov))

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        x0 = max(0, int(cx - rx - 1))
        x1 = min(self.w - 1, int(cx + rx + 1))
        y0 = max(0, int(cy - ry - 1))
        y1 = min(self.h - 1, int(cy + ry + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry)
                cov = 1.0 + 0.5 / max(rx, ry) - d
                if cov <= 0:
                    continue
                self.blend(x, y, color, alpha * (1.0 if cov >= 1 else cov))

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        """Filled rounded rectangle, anti-aliased via a distance field."""
        ix0 = max(0, int(x0) - 1)
        ix1 = min(self.w - 1, int(x1) + 1)
        iy0 = max(0, int(y0) - 1)
        iy1 = min(self.h - 1, int(y1) + 1)
        cx0, cy0, cx1, cy1 = x0 + r, y0 + r, x1 - r, y1 - r
        for y in range(iy0, iy1 + 1):
            for x in range(ix0, ix1 + 1):
                px, py = x + 0.5, y + 0.5
                qx = max(cx0 - px, 0.0, px - cx1)
                qy = max(cy0 - py, 0.0, py - cy1)
                d = math.hypot(qx, qy) - r
                cov = 0.5 - d
                if cov <= 0:
                    continue
                self.blend(x, y, color, alpha * (1.0 if cov >= 1 else cov))

    def capsule(self, ax, ay, bx, by, half, color, alpha=1.0):
        """Thick line segment with round caps."""
        x0 = max(0, int(min(ax, bx) - half - 1))
        x1 = min(self.w - 1, int(max(ax, bx) + half + 1))
        y0 = max(0, int(min(ay, by) - half - 1))
        y1 = min(self.h - 1, int(max(ay, by) + half + 1))
        dx, dy = bx - ax, by - ay
        seg2 = dx * dx + dy * dy or 1.0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + 0.5 - ax, y + 0.5 - ay
                t = (px * dx + py * dy) / seg2
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                d = math.hypot(px - dx * t, py - dy * t)
                cov = half + 0.5 - d
                if cov <= 0:
                    continue
                self.blend(x, y, color, alpha * (1.0 if cov >= 1 else cov))

    def poly(self, pts, color, alpha=1.0):
        """Filled polygon, even-odd scanline."""
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= yc < by) or (by <= yc < ay):
                    t = (yc - ay) / (by - ay)
                    xs.append(ax + t * (bx - ax))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(xs[k])), min(self.w - 1, int(xs[k + 1])) + 1):
                    self.blend(x, y, color, alpha)

    def arc(self, cx, cy, r, a0, a1, half, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.capsule(prev[0], prev[1], p[0], p[1], half, color, alpha)
            prev = p

    def heart(self, cx, cy, s, color, alpha=1.0):
        """Small heart: two discs plus a downward triangle."""
        self.disc(cx - s * 0.38, cy - s * 0.18, s * 0.42, color, alpha)
        self.disc(cx + s * 0.38, cy - s * 0.18, s * 0.42, color, alpha)
        self.poly([(cx - s * 0.78, cy - s * 0.05),
                   (cx + s * 0.78, cy - s * 0.05),
                   (cx, cy + s * 0.85)], color, alpha)

    def sparkle(self, cx, cy, s, color, alpha=1.0):
        self.poly([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28),
                   (cx + s, cy), (cx + s * 0.28, cy + s * 0.28),
                   (cx, cy + s), (cx - s * 0.28, cy + s * 0.28),
                   (cx - s, cy), (cx - s * 0.28, cy - s * 0.28)], color, alpha)

    def steam(self, x, y_top, y_bot, phase):
        """One wavy steam curl, fading as it rises."""
        pts = []
        steps = 24
        for i in range(steps + 1):
            t = i / steps
            y = y_bot + (y_top - y_bot) * t
            xx = x + 14 * math.sin(t * 5.2 + phase)
            pts.append((xx, y))
        for i in range(len(pts) - 1):
            a = 0.55 * (1.0 - i / (len(pts) - 1)) + 0.08
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                         5.0, (255, 255, 255), a)


def draw():
    c = Canvas(W, H)
    c.vgrad(CREAM_BG_TOP, CREAM_BG_BOT)

    # Warm sun glow, top left, and soft dots.
    c.disc(150, 130, 120, SUN_GLOW, 0.55)
    c.disc(150, 130, 70, SUN_GLOW, 0.5)
    for (x, y, r) in [(640, 120, 7), (90, 300, 5), (690, 330, 6),
                      (120, 470, 5), (660, 480, 5), (560, 90, 5)]:
        c.disc(x, y, r, GOLD, 0.45)

    # Table.
    c.rrect(-10, 580, 778, 778, 18, TABLE_TOP)
    c.rrect(-10, 640, 778, 778, 18, TABLE_BOT)
    c.capsule(0, 582, 768, 582, 3, TABLE_EDGE, 0.55)

    # Ground shadow under the robot.
    c.ellipse(384, 612, 175, 26, SHADOW, 0.20)
    c.ellipse(384, 608, 140, 20, SHADOW, 0.15)

    # ---- robot: antenna, ears, head ----
    c.capsule(384, 200, 384, 148, 6, OUTLINE)
    c.disc(384, 136, 17, CORAL)
    c.disc(379, 131, 6, WHITE, 0.85)
    c.heart(384, 100, 13, CORAL_DARK, 0.95)
    c.disc(256, 288, 20, ROBOT_TEAL_DARK)
    c.disc(256, 288, 13, ROBOT_TEAL)
    c.disc(512, 288, 20, ROBOT_TEAL_DARK)
    c.disc(512, 288, 13, ROBOT_TEAL)

    # Head with soft outline.
    c.rrect(254, 192, 514, 376, 48, OUTLINE)
    c.rrect(260, 198, 508, 370, 44, ROBOT_CREAM)
    # Head shine.
    c.ellipse(300, 228, 52, 22, WHITE, 0.35)

    # Eyes: big, bright, looking slightly up at the coffee steam.
    for ex in (330, 438):
        c.ellipse(ex, 282, 31, 40, WHITE)
        c.disc(ex + 2, 288, 15, EYE_DARK)
        c.disc(ex - 4, 280, 5, WHITE, 0.95)
        c.disc(ex + 8, 294, 3, WHITE, 0.7)
    # Happy eyebrows.
    c.arc(330, 246, 26, math.pi * 1.15, math.pi * 1.85, 4, OUTLINE, 0.9)
    c.arc(438, 246, 26, math.pi * 1.15, math.pi * 1.85, 4, OUTLINE, 0.9)
    # Blush cheeks.
    c.ellipse(298, 336, 24, 13, BLUSH, 0.85)
    c.ellipse(470, 336, 24, 13, BLUSH, 0.85)
    # Open delighted smile.
    c.arc(384, 322, 36, math.radians(25), math.radians(155), 6, OUTLINE)
    c.ellipse(384, 352, 16, 7, (146, 74, 60), 0.9)

    # ---- body ----
    c.rrect(282, 372, 486, 566, 40, OUTLINE)
    c.rrect(288, 378, 480, 560, 36, ROBOT_TEAL)
    c.ellipse(330, 410, 46, 20, WHITE, 0.28)
    # Belly panel.
    c.rrect(312, 420, 456, 540, 26, OUTLINE)
    c.rrect(316, 424, 452, 536, 23, BELLY)
    c.heart(384, 470, 20, CORAL)
    c.disc(352, 512, 5, ROBOT_TEAL_DARK)
    c.disc(384, 512, 5, ROBOT_TEAL_DARK)
    c.disc(416, 512, 5, ROBOT_TEAL_DARK)

    # Feet.
    c.ellipse(330, 566, 42, 18, OUTLINE)
    c.ellipse(330, 564, 37, 15, ROBOT_TEAL_DARK)
    c.ellipse(438, 566, 42, 18, OUTLINE)
    c.ellipse(438, 564, 37, 15, ROBOT_TEAL_DARK)

    # Arms reaching in to hold the cup (drawn before the cup).
    c.capsule(296, 424, 318, 505, 15, OUTLINE)
    c.capsule(296, 424, 318, 505, 11, ROBOT_TEAL)
    c.capsule(472, 424, 450, 505, 15, OUTLINE)
    c.capsule(472, 424, 450, 505, 11, ROBOT_TEAL)
    # Little hands gripping the cup sides.
    c.disc(310, 510, 15, ROBOT_CREAM)
    c.disc(458, 510, 15, ROBOT_CREAM)

    # ---- coffee cup, the hero prop ----
    # Saucer.
    c.ellipse(384, 570, 118, 18, WHITE, 0.95)
    c.ellipse(384, 568, 118, 16, CUP_WHITE)
    c.ellipse(384, 568, 96, 12, (232, 226, 216), 0.8)
    # Cup body: trapezoid with rounded bottom.
    c.poly([(302, 462), (466, 462), (446, 560), (322, 560)], CUP_WHITE)
    c.disc(322, 560, 10, CUP_WHITE)
    c.disc(446, 560, 10, CUP_WHITE)
    c.rrect(302, 458, 466, 476, 8, (240, 236, 228))
    # Coral band with a tiny heart.
    c.poly([(304, 510), (464, 510), (458, 540), (310, 540)], CORAL)
    c.heart(384, 525, 9, WHITE, 0.95)
    # Cup outline strokes (left/right edges).
    c.capsule(302, 462, 322, 560, 3, OUTLINE, 0.85)
    c.capsule(466, 462, 446, 560, 3, OUTLINE, 0.85)
    # Handle on the right.
    c.arc(472, 512, 24, math.radians(-70), math.radians(70), 7, OUTLINE)
    c.arc(472, 512, 24, math.radians(-70), math.radians(70), 4, CUP_WHITE)
    # Coffee surface with a latte heart.
    c.ellipse(384, 464, 78, 15, COFFEE)
    c.ellipse(384, 464, 64, 11, LATTE)
    c.heart(384, 464, 8, (255, 250, 238), 0.95)
    # Steam curls rising from the cup.
    c.steam(356, 384, 454, 0.0)
    c.steam(396, 372, 452, 2.1)
    c.steam(432, 392, 454, 4.2)

    # ---- floating charm: hearts and sparkles ----    c.heart(178, 168, 16, CORAL, 0.95)
    c.heart(606, 208, 13, CORAL_DARK, 0.9)
    c.heart(622, 430, 12, CORAL, 0.9)
    c.heart(146, 440, 12, CORAL_DARK, 0.9)
    c.sparkle(560, 150, 16, GOLD)
    c.sparkle(210, 330, 12, GOLD)
    c.sparkle(586, 330, 11, GOLD)
    c.sparkle(96, 210, 10, GOLD)

    return c


def png_bytes(c):
    raw = bytearray()
    for y in range(c.h):
        raw.append(0)  # filter: none
        raw += c.px[y * c.w * 3:(y + 1) * c.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    data = png_bytes(draw())
    out = os.environ.get("OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"wrote {out} {len(data)} bytes")


if __name__ == "__main__":
    main()
