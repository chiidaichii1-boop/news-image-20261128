#!/usr/bin/env python3
"""The World in One Day -- Saturday, 28 November 2026.

A pure-stdlib Python program that draws a newspaper-style PNG summing up
the world news of Saturday 28 November 2026: one lead story, five more
story panels and a markets strip, all drawn with a hand-built 5x7 bitmap
font and a from-scratch PNG encoder (zlib + struct only).

Deterministic: no clock reads, no randomness, no network, no dict-order
dependence. Two runs write byte-identical files.

Usage:
    MAKEFUN_OUTPUT_DIR=out python3 main.py
Writes <output_dir>/entry.png (1024 x 1024, under 1 MiB).
"""

import os
import struct
import zlib

# ---------------------------------------------------------------------------
# 5x7 bitmap font, drawn from scratch. Each glyph is 7 rows of 5 cells,
# '#' = ink, '.' = blank. Only capitals, digits and common punctuation:
# every string the program draws is upper-cased first.
# ---------------------------------------------------------------------------

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".###.", "..##.", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "#...."),
    "'": ("..#..", "..#..", "..#..", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", ".#..#", "#...#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
}

# Punctuation the news text uses that the font lacks: map them to the
# nearest glyph so draw_text never meets an unknown character.
FALLBACKS = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
             "\u2013": "-", "\u2014": "-", "\u00b7": "-", "\u2026": "."}


def glyph_for(ch):
    if ch in FONT:
        return FONT[ch]
    if ch in FALLBACKS:
        return FONT[FALLBACKS[ch]]
    return FONT[" "]


# ---------------------------------------------------------------------------
# Canvas: a plain RGB bytearray with small drawing primitives.
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(bytes(bg)) * (width * height)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def border(self, x, y, w, h, color, t=2):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        # Bresenham's line, with a square brush of size t.
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.fill_rect(x - t // 2, y - t // 2, t, t, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, color, fill=True):
        if fill:
            for dy in range(-r, r + 1):
                dx = int((r * r - dy * dy) ** 0.5)
                self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)
        else:
            steps = max(8, 8 * r)
            prev = None
            for i in range(steps + 1):
                a = 2.0 * 3.141592653589793 * i / steps
                p = (int(cx + r * _cos(a)), int(cy + r * _sin(a)))
                if prev is not None:
                    self.line(prev[0], prev[1], p[0], p[1], color, 1)
                prev = p

    def poly(self, points, color):
        # Scanline fill for a simple polygon (works for convex shapes).
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    if y1 != y0:
                        xs.append(x0 + (y - y0) * (x1 - x0) // (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.fill_rect(xs[j], y, xs[j + 1] - xs[j] + 1, 1, color)


def _cos(a):
    # Tiny cosine via Taylor series (stdlib math is fine too, but this keeps
    # the module dependency list to os/struct/zlib).
    a = a % 6.283185307179586
    term = 1.0
    total = 1.0
    for n in range(1, 9):
        term *= -a * a / ((2 * n - 1) * (2 * n))
        total += term
    return total


def _sin(a):
    return _cos(a - 1.5707963267948966)


# ---------------------------------------------------------------------------
# PNG encoder: signature, IHDR, one IDAT, IEND. zlib level fixed at 9.
# ---------------------------------------------------------------------------

def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter type 0 (None) for every scanline
        raw += canvas.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------------------
# Text: draw with the bitmap font, upper-cased, with greedy word wrap.
# ---------------------------------------------------------------------------

CHAR_ADV = 6  # 5 px glyph + 1 px gap, at scale 1


def text_width(text, scale):
    text = text.upper()
    if not text:
        return 0
    return len(text) * CHAR_ADV * scale - scale


def draw_text(canvas, x, y, text, scale, color):
    text = text.upper()
    cx = x
    for ch in text:
        glyph = glyph_for(ch)
        for ry, row in enumerate(glyph):
            for rx, cell in enumerate(row):
                if cell == "#":
                    canvas.fill_rect(cx + rx * scale, y + ry * scale,
                                     scale, scale, color)
        cx += CHAR_ADV * scale
    return cx


def draw_text_centered(canvas, cx, y, text, scale, color):
    draw_text(canvas, cx - text_width(text, scale) // 2, y, text, scale, color)


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width px."""
    words = text.upper().split(" ")
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            # A single over-long word is hard-split by characters.
            while text_width(word, scale) > max_width:
                cut = max_width // (CHAR_ADV * scale)
                lines.append(word[:cut])
                word = word[cut:]
            current = word
    if current:
        lines.append(current)
    return lines


def draw_wrapped(canvas, x, y, text, scale, max_width, color, line_gap=4):
    lines = wrap_text(text, scale, max_width)
    line_h = 7 * scale + line_gap
    for i, line in enumerate(lines):
        draw_text(canvas, x, y + i * line_h, line, scale, color)
    return y + len(lines) * line_h


# ---------------------------------------------------------------------------
# Small pictograms, one per story, drawn with the canvas primitives.
# Each takes the top-left corner of a square box and its side length.
# ---------------------------------------------------------------------------

def icon_blast(canvas, x, y, s, color):
    # Warning triangle with a burst inside.
    cx, cy = x + s // 2, y + s // 2
    canvas.poly([(cx, y + 2), (x + s - 2, y + s - 2), (x + 2, y + s - 2)],
                color)
    canvas.poly([(cx, y + 10), (x + s - 10, y + s - 8), (x + 10, y + s - 8)],
                (247, 243, 234))
    canvas.fill_rect(cx - 2, cy - 8, 4, 14, color)
    canvas.fill_rect(cx - 2, cy + 9, 4, 4, color)


def icon_ballot(canvas, x, y, s, color):
    # A ballot box with a paper slip going in.
    canvas.border(x + 6, y + s // 2, s - 12, s // 2 - 4, color, 3)
    canvas.fill_rect(x + 6, y + s // 2, s - 12, 5, color)
    canvas.fill_rect(x + s // 2 - 3, y + 4, 6, s // 2 - 2, (255, 255, 255))
    canvas.border(x + s // 2 - 3, y + 4, 6, s // 2 - 2, color, 2)
    canvas.line(x + s // 2 - 10, y + s - 12, x + s // 2 - 2, y + s - 6,
                color, 3)
    canvas.line(x + s // 2 - 2, y + s - 6, x + s // 2 + 12, y + s - 20,
                color, 3)


def icon_vote(canvas, x, y, s, color):
    # A raised hand of ballots: circle with a big check mark.
    cx, cy = x + s // 2, y + s // 2
    canvas.circle(cx, cy, s // 2 - 2, color, fill=False)
    canvas.line(x + s // 4, cy, x + s // 2 - 2, cy + s // 5, color, 4)
    canvas.line(x + s // 2 - 2, cy + s // 5, x + 3 * s // 4 + 4,
                cy - s // 4, color, 4)


def icon_plane(canvas, x, y, s, color):
    # A simple aircraft seen from above, nose pointing up-right.
    cx, cy = x + s // 2, y + s // 2
    canvas.poly([(cx + s // 4, y + 4), (cx + s // 4 + 6, cy),
                 (cx + s // 4, y + s - 10), (cx + s // 4 - 6, cy)], color)
    canvas.poly([(cx - s // 4, cy - 4), (cx + s // 4, cy - 2),
                 (cx + s // 4, cy + 4), (cx - s // 4, cy + 6)], color)
    canvas.line(cx - s // 4, cy, x + 4, cy + s // 4, color, 3)
    canvas.line(cx - s // 4, cy, x + 4, cy - s // 4, color, 3)


def icon_drone(canvas, x, y, s, color):
    # A quadcopter: four rotor discs joined to a central body.
    cx, cy = x + s // 2, y + s // 2
    r = s // 6
    for ox, oy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        px, py = cx + ox * (s // 4), cy + oy * (s // 4)
        canvas.circle(px, py, r, color, fill=False)
        canvas.line(px, py, cx, cy, color, 3)
    canvas.fill_rect(cx - r, cy - r // 2, 2 * r, r, color)
    canvas.fill_rect(cx - 3, cy + r // 2, 6, r, color)


def icon_oil(canvas, x, y, s, color):
    # An oil derrick: a tapering tower with cross braces.
    canvas.line(x + s // 4, y + s - 4, x + s // 2 - 4, y + 4, color, 4)
    canvas.line(x + 3 * s // 4, y + s - 4, x + s // 2 + 4, y + 4, color, 4)
    canvas.line(x + s // 4 + 6, y + s - 14, x + 3 * s // 4 - 6, y + s - 26,
                color, 3)
    canvas.line(x + s // 4 + 8, y + s - 30, x + 3 * s // 4 - 8, y + s - 18,
                color, 3)
    canvas.hline(x + s // 4 - 2, y + s - 4, s // 2 + 4, color, 4)
    canvas.circle(x + s // 2, y + s // 4, 5, color, fill=True)


ICONS = {
    "blast": icon_blast,
    "ballot": icon_ballot,
    "vote": icon_vote,
    "plane": icon_plane,
    "drone": icon_drone,
    "oil": icon_oil,
}

# ---------------------------------------------------------------------------
# Colours and layout.
# ---------------------------------------------------------------------------

PAPER = (247, 243, 234)
INK = (26, 26, 26)
NAVY = (18, 38, 76)
GOLD = (198, 158, 62)
RED = (178, 34, 34)
TEAL = (0, 110, 100)
GREEN = (34, 110, 60)
ORANGE = (180, 90, 20)
WHITE = (255, 255, 255)
PANEL_LINE = (205, 198, 185)
MUTED = (90, 85, 75)

W, H = 1024, 1024
MARGIN = 24
CONTENT_W = W - 2 * MARGIN

# The day's news, as reported on Saturday 28 November 2026.
LEAD = {
    "tag": "LEAD STORY - AFGHANISTAN",
    "tag_color": RED,
    "headline": "Blast beside school kills 10 in Afghanistan",
    "body": ("An explosion at an explosives depot beside a school in "
             "Asadabad, Kunar, killed 10 people, most of them students, "
             "and wounded about 110."),
    "icon": "blast",
}

STORIES = [
    {
        "tag": "TAIWAN",
        "tag_color": NAVY,
        "headline": "Opposition holds Taipei in local vote",
        "body": ("The Kuomintang held Taipei and New Taipei, though the "
                 "ruling party gained seats."),
        "icon": "ballot",
    },
    {
        "tag": "SPAIN",
        "tag_color": TEAL,
        "headline": "Spain heads to snap election",
        "body": ("Voters go to the polls on Sunday. Polls suggest the "
                 "People's Party and Vox could win a majority."),
        "icon": "vote",
    },
    {
        "tag": "MYANMAR",
        "tag_color": ORANGE,
        "headline": "Airstrike hits wedding, about 20 killed",
        "body": ("An air strike hit a wedding venue in a conflict area "
                 "on Saturday, witnesses said."),
        "icon": "plane",
    },
    {
        "tag": "UKRAINE",
        "tag_color": GREEN,
        "headline": "Russia says it downed 1,246 drones",
        "body": ("Moscow claimed one of the war's highest nightly "
                 "totals. Nine civilians were killed in Ukraine."),
        "icon": "drone",
    },
]

WIDE = {
    "tag": "FALKLAND ISLANDS",
    "tag_color": NAVY,
    "headline": "Tribunal rejects Argentina's bid to halt Falklands oil drilling",
    "body": "The Law of the Sea tribunal voted 18-3 that it lacked jurisdiction.",
    "icon": "oil",
}

MARKETS = "MARKETS:  S&P 500 +1.6%   NASDAQ +2.3%   BRENT $90.84   FTSE 100 +0.84%"
FOOTER = "SIX STORIES THAT DEFINED SATURDAY, 28 NOVEMBER 2026"


def draw_panel(canvas, x, y, w, h, story, headline_scale=3):
    canvas.fill_rect(x, y, w, h, WHITE)
    canvas.border(x, y, w, h, PANEL_LINE, 2)
    pad = 20
    icon_s = 48 if headline_scale == 3 else 64
    ix = x + w - pad - icon_s
    iy = y + 14
    ICONS[story["icon"]](canvas, ix, iy, icon_s, story["tag_color"])
    draw_text(canvas, x + pad, y + 16, story["tag"], 2, story["tag_color"])
    canvas.hline(x + pad, y + 38, w - 2 * pad, PANEL_LINE, 2)
    head_w = w - 2 * pad - (icon_s + 12)
    hy = y + 52
    hy = draw_wrapped(canvas, x + pad, hy, story["headline"],
                      headline_scale, head_w, INK, line_gap=4)
    draw_wrapped(canvas, x + pad, hy + 10, story["body"], 2,
                 w - 2 * pad, MUTED, line_gap=4)


def draw_newspaper():
    canvas = Canvas(W, H, PAPER)

    # Masthead.
    canvas.fill_rect(MARGIN, 24, CONTENT_W, 116, NAVY)
    canvas.fill_rect(MARGIN, 140, CONTENT_W, 4, GOLD)
    draw_text_centered(canvas, W // 2, 42, "THE WORLD IN ONE DAY", 5, WHITE)
    draw_text_centered(canvas, W // 2, 96, "SATURDAY, 28 NOVEMBER 2026", 3,
                       GOLD)

    # Lead story, full width.
    draw_panel(canvas, MARGIN, 156, CONTENT_W, 220, LEAD, headline_scale=4)

    # Four stories in a 2 x 2 grid.
    gw = (CONTENT_W - 20) // 2
    grid_y = (392, 616)
    grid_x = (MARGIN, MARGIN + gw + 20)
    for i, story in enumerate(STORIES):
        draw_panel(canvas, grid_x[i % 2], grid_y[i // 2], gw, 208, story,
                   headline_scale=3)

    # Fifth story: a wide strip.
    x, y, w, h = MARGIN, 840, CONTENT_W, 88
    canvas.fill_rect(x, y, w, h, WHITE)
    canvas.border(x, y, w, h, PANEL_LINE, 2)
    ICONS[WIDE["icon"]](canvas, x + w - 20 - 48, y + 20, 48,
                        WIDE["tag_color"])
    draw_text(canvas, x + 20, y + 12, WIDE["tag"], 2, WIDE["tag_color"])
    draw_text(canvas, x + 20, y + 36, WIDE["headline"], 2, INK)
    draw_text(canvas, x + 20, y + 60, WIDE["body"], 2, MUTED)

    # Markets strip.
    canvas.fill_rect(MARGIN, 944, CONTENT_W, 40, NAVY)
    draw_text_centered(canvas, W // 2, 957, MARKETS, 2, WHITE)

    # Footer.
    draw_text_centered(canvas, W // 2, 996, FOOTER, 2, MUTED)

    return canvas


# ---------------------------------------------------------------------------
# Entrypoint: paths come from the environment, with /input and /output as
# fallbacks. The output directory is created if needed, never deleted.
# ---------------------------------------------------------------------------

def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    _ = input_dir  # The news is baked into this program; no input is read.
    os.makedirs(output_dir, exist_ok=True)
    canvas = draw_newspaper()
    path = os.path.join(output_dir, "entry.png")
    size = write_png(canvas, path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
