#!/usr/bin/env python3
"""The World Today - Friday 27 November 2026.

A broadsheet front page drawn entirely in code. Six stories from the
day's news, each checked against reporting from 26-27 November 2026:

  * CAIRO - a fuel tanker overturned on the Ring Road at rush hour;
    the fire engulfed 27 vehicles, 31 people died, and prosecutors
    detained the driver (Reuters, CNN, AP).
  * NORTH KOREA - Kim Jong Un toured nuclear-material plants and
    ordered wider deployment of tactical nuclear weapons, calling
    the North's nuclear status irreversible (KCNA via Reuters, AP).
  * SPACE - the US FCC authorised SpaceX to launch up to 1 million
    Starmind orbital data-centre satellites, first one by 2033
    (FCC, CNN, Wall Street Journal).
  * IBIZA - the tanker Med Emre sank off Ibiza with 7,000 tonnes of
    diesel aboard; one crew member died and Spain activated its
    maritime pollution plan (Reuters).
  * GAZA - Israeli strikes killed seven Palestinians, including
    deputy education minister Khaled Abu Nada and his wife, despite
    the ceasefire; Kushner urged Israel out of its wartime mindset
    (Anadolu, Reuters, Al Jazeera).
  * UKRAINE - Moscow agreed Europe will join the next peace talks,
    expected in early December, and the US approved a $622M F-16
    sustainment sale paid by four European allies (RBK-Ukraine,
    US State Department).

Standard library only. A hand-built 5x7 bitmap alphabet draws every
letter and a small PNG encoder assembles the bytes, so the program
needs no network, no fonts and no licensed artwork. It writes one
1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
The output is fully deterministic: two runs write identical bytes.
"""

import hashlib
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)
INK = (20, 20, 20)
NAVY = (27, 42, 74)
NAVY_DARK = (18, 30, 56)
GOLD = (192, 122, 18)
GOLD_LIGHT = (232, 176, 64)
RED = (179, 38, 30)
RED_DARK = (122, 22, 18)
ORANGE = (226, 108, 22)
YELLOW = (242, 196, 48)
TEAL = (14, 107, 107)
BLUE = (36, 90, 160)
SKY = (158, 196, 232)
GRAY = (110, 110, 104)
GRAY_LIGHT = (214, 210, 198)
DARK = (32, 36, 42)
SMOKE = (88, 92, 100)
WHITE = (255, 255, 255)
GREEN = (46, 125, 50)
SEA = (16, 92, 110)
SEA_DARK = (10, 60, 74)

# ------------------------------------------------------------- bitmap font
# Uppercase 5x7 alphabet, digits and punctuation. Each glyph is 7 rows
# of 5 cells; '#' is ink, '.' is blank. Only capitals are used, so the
# small-letter shapes that blur at this size never appear.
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
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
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
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
}
BLANK_GLYPH = (".....", ".....", ".....", ".....", ".....", ".....", ".....")


def glyph_of(ch):
    """Return the 7-row bitmap for one character (unknown -> blank)."""
    return FONT.get(ch, BLANK_GLYPH)


# ------------------------------------------------------------------- canvas
class Canvas:
    """A plain RGB byte buffer with small drawing primitives."""

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.buf = bytearray(background * (width * height))

    def put(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, color)

    def frame(self, x, y, w, h, color, thick=2):
        self.rect(x, y, w, thick, color)
        self.rect(x, y + h - thick, w, thick, color)
        self.rect(x, y, thick, h, color)
        self.rect(x + w - thick, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line, endpoints included."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.put(x, y, color)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            span = int((r * r - (yy - cy) * (yy - cy)) ** 0.5)
            for xx in range(cx - span, cx + span + 1):
                self.put(xx, yy, color)

    def triangle(self, ax, ay, bx, by, cx, cy, color):
        """Scanline-filled triangle, vertices in any order."""
        pts = sorted(((ax, ay), (bx, by), (cx, cy)), key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        for y in range(y0, y2 + 1):
            if y < y1:
                if y1 == y0:
                    xa = xb = x0
                else:
                    xa = x0 + (x1 - x0) * (y - y0) / (y1 - y0)
                    xb = x0 + (x2 - x0) * (y - y0) / (y2 - y0)
            else:
                if y2 == y1:
                    xa = xb = x1
                else:
                    xa = x1 + (x2 - x1) * (y - y1) / (y2 - y1)
                    xb = x0 + (x2 - x0) * (y - y0) / (y2 - y0)
            lo, hi = (int(xa), int(xb)) if xa <= xb else (int(xb), int(xa))
            for x in range(lo, hi + 1):
                self.put(x, y, color)


# --------------------------------------------------------------------- text
def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(canvas, x, y, text, scale, color):
    """Draw one line of capitals; returns the x just past the text."""
    cx = x
    for ch in text:
        rows = glyph_of(ch)
        for gy, row in enumerate(rows):
            for gx, cell in enumerate(row):
                if cell == "#":
                    canvas.rect(
                        cx + gx * scale, y + gy * scale, scale, scale, color
                    )
        cx += 6 * scale
    return cx


def draw_centred(canvas, cx, y, text, scale, color):
    draw_text(canvas, cx - text_width(text, scale) // 2, y, text, scale, color)


def wrap_lines(text, max_chars):
    """Greedy word wrap; a word longer than the limit is hard-split."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        if len(word) > max_chars:
            if cur:
                lines.append(cur)
                cur = ""
            while len(word) > max_chars:
                lines.append(word[:max_chars])
                word = word[max_chars:]
            cur = word
            continue
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(canvas, x, y, text, scale, color, max_chars, max_lines=None,
                 bottom=None):
    """Draw wrapped lines, stopping before any line would cross `bottom`.

    The guard is what keeps a long body inside its own panel: a line
    whose glyphs would pass the panel's bottom edge is never drawn.
    """
    lines = wrap_lines(text, max_chars)
    if max_lines is not None:
        lines = lines[:max_lines]
    line_h = 7 * scale + 4
    drawn = 0
    for i, line in enumerate(lines):
        top = y + i * line_h
        if bottom is not None and top + 7 * scale > bottom:
            break
        draw_text(canvas, x, top, line, scale, color)
        drawn += 1
    return y + drawn * line_h


# ------------------------------------------------------------------ artwork
def art_flame(canvas, x, y, w, h):
    """A tanker fire: dark smoke panel, one big flame, road below."""
    canvas.rect(x, y, w, h, DARK)
    for i in range(3):
        canvas.disc(x + 28 + i * 34, y + 26, 12, SMOKE)
        canvas.disc(x + 44 + i * 34, y + 18, 9, SMOKE)
    canvas.rect(x, y + h - 26, w, 26, (58, 58, 58))
    canvas.rect(x, y + h - 30, w, 4, GOLD_LIGHT)
    cx = x + w // 2
    base = y + h - 30
    canvas.triangle(cx - 58, base, cx + 58, base, cx, y + 34, RED)
    canvas.triangle(cx - 40, base, cx + 40, base, cx, y + 52, ORANGE)
    canvas.triangle(cx - 22, base, cx + 22, base, cx, y + 72, YELLOW)
    canvas.rect(x + 18, base - 14, 26, 14, INK)
    canvas.rect(x + w - 44, base - 14, 26, 14, INK)


def art_rocket(canvas, x, y, w, h):
    """A missile rising past a ring of warheads.

    Every vertical offset is a fraction of the box height, so the
    rocket keeps its shape whether the strip is tall or short.
    """
    canvas.rect(x, y, w, h, NAVY_DARK)
    cx, cy = x + w // 2, y + h // 2
    for fx, fy in ((-0.35, -0.32), (0.35, -0.32), (-0.38, 0.30),
                   (0.38, 0.30), (0, -0.44)):
        canvas.disc(cx + int(fx * w), cy + int(fy * h), 4, GOLD_LIGHT)
    nose = y + h * 13 // 100
    body_top = y + h * 37 // 100
    body_bot = y + h * 80 // 100
    canvas.triangle(cx - 12, body_top, cx + 12, body_top, cx, nose, WHITE)
    canvas.rect(cx - 12, body_top, 24, body_bot - body_top, WHITE)
    fin_top = y + h * 72 // 100
    fin_bot = y + h * 92 // 100
    canvas.triangle(cx - 12, fin_top, cx - 26, fin_bot, cx - 12, fin_bot - 8, RED)
    canvas.triangle(cx + 12, fin_top, cx + 26, fin_bot, cx + 12, fin_bot - 8, RED)
    canvas.disc(cx, y + h * 57 // 100, 5, RED)
    flame_top = y + h * 86 // 100
    canvas.triangle(cx - 8, flame_top, cx + 8, flame_top, cx, y + h - 4, ORANGE)
    canvas.rect(x, y + h - 6, w, 6, GOLD)


def art_satellite(canvas, x, y, w, h):
    """One satellite and the constellation it joins."""
    canvas.rect(x, y, w, h, (10, 18, 34))
    for dx, dy in ((-70, -30), (-38, 34), (64, -34), (44, 30), (0, -38), (-8, 38)):
        canvas.disc(x + w // 2 + dx, y + h // 2 + dy, 3, WHITE)
    cx, cy = x + w // 2, y + h // 2
    canvas.rect(cx - 58, cy - 8, 34, 16, BLUE)
    canvas.rect(cx + 24, cy - 8, 34, 16, BLUE)
    canvas.line(cx - 58, cy, cx - 24, cy, GOLD_LIGHT)
    canvas.line(cx + 24, cy, cx + 58, cy, GOLD_LIGHT)
    canvas.rect(cx - 22, cy - 14, 44, 28, (200, 208, 216))
    canvas.rect(cx - 22, cy - 14, 44, 6, GOLD)
    canvas.disc(cx, cy + 2, 5, NAVY)
    canvas.line(cx + 10, cy - 14, cx + 22, cy - 30, WHITE)
    canvas.disc(cx + 22, cy - 30, 3, YELLOW)


def art_ship(canvas, x, y, w, h):
    """A tanker going down, waves closing over it, one oil drop."""
    canvas.rect(x, y, w, h, SEA)
    canvas.disc(x + w - 34, y + 26, 16, GOLD_LIGHT)
    canvas.rect(x, y + h - 34, w, 34, SEA_DARK)
    cx = x + w // 2
    canvas.line(cx - 74, y + 58, cx - 66, y + 34, WHITE)
    canvas.line(cx - 66, y + 34, cx - 66, y + 58, WHITE)
    canvas.rect(cx - 78, y + 58, 156, 12, (30, 30, 30))
    canvas.triangle(cx - 78, y + 70, cx + 78, y + 70, cx + 62, y + h - 34, (30, 30, 30))
    canvas.rect(cx - 30, y + 44, 60, 14, (30, 30, 30))
    for i in range(4):
        wx = x + 12 + i * 34
        canvas.line(wx, y + h - 18, wx + 12, y + h - 26, WHITE)
        canvas.line(wx + 12, y + h - 26, wx + 24, y + h - 18, WHITE)
    canvas.disc(x + 26, y + 30, 7, INK)
    canvas.triangle(x + 19, y + 30, x + 33, y + 30, x + 26, y + 16, INK)


def art_city(canvas, x, y, w, h):
    """A shelled skyline under smoke, one white dove of truce.

    Towers, windows and the dove are all placed as fractions of the
    box, so the skyline fills a wide strip as well as a narrow one
    and nothing is drawn below the box edge.
    """
    canvas.rect(x, y, w, h, (74, 74, 84))
    canvas.disc(x + w // 10, y + h // 5, 10, SMOKE)
    canvas.disc(x + w // 5, y + h // 7, 8, SMOKE)
    canvas.disc(x + 62 * w // 100, y + h // 4, 11, SMOKE)
    base = y + h - 6
    towers = [
        (4, 55, 14),
        (22, 40, 13),
        (40, 65, 15),
        (58, 47, 13),
        (78, 58, 14),
    ]
    drawn = []
    for fx, ft, fw in towers:
        bx = x + fx * w // 100
        top = y + ft * h // 100
        bw = fw * w // 100
        canvas.rect(bx, top, bw, base - top, DARK)
        drawn.append((bx, top, bw))
    for i in (1, 3):
        bx, top, bw = drawn[i]
        canvas.rect(bx, top, bw, 6, RED)
    for bx, top, bw in drawn:
        for wy in (top + 10, top + 24):
            if wy + 9 < base:
                canvas.rect(bx + 8, wy, 7, 9, GOLD_LIGHT)
                if bw > 30:
                    canvas.rect(bx + bw - 15, wy, 7, 9, GOLD_LIGHT)
    cx, cy = x + 88 * w // 100, y + h // 4
    canvas.disc(cx, cy, 7, WHITE)
    canvas.disc(cx + 10, cy - 4, 4, WHITE)
    canvas.triangle(cx - 20, cy - 2, cx - 6, cy - 2, cx - 15, cy - 15, WHITE)
    canvas.triangle(cx + 6, cy - 2, cx + 20, cy - 2, cx + 15, cy - 15, WHITE)


def art_jet(canvas, x, y, w, h):
    """An F-16 over a ring of four European stars."""
    canvas.rect(x, y, w, h, SKY)
    for dx, dy in ((-56, -30), (56, -30), (-56, 30), (56, 30)):
        canvas.disc(x + w // 2 + dx, y + h // 2 + dy, 4, GOLD)
    cx, cy = x + w // 2, y + h // 2
    canvas.triangle(cx - 66, cy + 6, cx + 70, cy - 6, cx + 70, cy + 10, NAVY)
    canvas.triangle(cx - 66, cy + 6, cx - 20, cy - 16, cx - 8, cy + 6, NAVY)
    canvas.triangle(cx - 66, cy + 6, cx - 20, cy + 24, cx - 8, cy + 6, NAVY)
    canvas.rect(cx - 78, cy - 2, 84, 10, NAVY)
    canvas.triangle(cx + 6, cy - 2, cx + 6, cy - 20, cx + 18, cy - 2, NAVY)
    canvas.disc(cx + 44, cy + 1, 4, GOLD_LIGHT)
    canvas.line(cx - 84, cy + 18, cx - 108, cy + 26, WHITE)
    canvas.line(cx - 84, cy + 22, cx - 108, cy + 30, WHITE)


# ------------------------------------------------------------------- layout
def panel(canvas, x, y, w, h, accent):
    canvas.rect(x, y, w, h, WHITE)
    canvas.rect(x, y, w, 6, accent)
    canvas.frame(x, y, w, h, INK, 2)


def story_panel(canvas, x, y, w, h, art, accent, kicker, headline, body, art_h):
    """One story: picture strip on top, kicker, headline, body text.

    Every offset is measured from the panel's own top, and the body is
    clipped at the panel's bottom edge, so no story can paint over the
    row below it (the builder's first draft did exactly that).
    """
    panel(canvas, x, y, w, h, accent)
    art(canvas, x + 10, y + 14, w - 20, art_h)
    draw_text(canvas, x + 16, y + art_h + 20, kicker, 2, accent)
    hy = y + art_h + 38
    for i, line in enumerate(headline):
        draw_text(canvas, x + 16, hy + i * 22, line, 3, INK)
    by = hy + len(headline) * 22 + 8
    chars = (w - 32) // 12
    draw_wrapped(canvas, x + 16, by, body, 2, INK, chars,
                 bottom=y + h - 8)


# Each story is (picture, accent, kicker, headline lines, body). Bodies
# are trimmed to what their panel holds: 24 chars a line in the narrow
# row, 38 in the wide row, so every line stays inside its own panel.
ROW2_STORIES = [
    (art_rocket, NAVY, "NORTH KOREA",
     ["KIM VOWS MORE", "NUCLEAR ARMS"],
     "KIM JONG UN TOURED NUCLEAR PLANTS AND ORDERED WIDER "
     "TACTICAL WEAPONS USE."),
    (art_satellite, BLUE, "SPACE - USA",
     ["FCC CLEARS 1M", "ORBITAL DATA", "CENTRES"],
     "SPACEX MAY LAUNCH 1 MILLION STARMIND SATELLITES BY 2033."),
    (art_ship, TEAL, "SPAIN - IBIZA",
     ["TANKER SINKS", "OFF IBIZA"],
     "THE MED EMRE SANK WITH 7,000 TONNES OF DIESEL. ONE DIED. "
     "SPAIN RACES TO CONTAIN A SPILL."),
]
ROW3_STORIES = [
    (art_city, RED_DARK, "GAZA",
     ["SEVEN KILLED IN", "GAZA STRIKES"],
     "ISRAELI STRIKES KILLED SEVEN, INCLUDING DEPUTY EDUCATION "
     "MINISTER KHALED ABU NADA AND HIS WIFE, DESPITE THE CEASEFIRE. "
     "KUSHNER: QUIT WARTIME MINDSET."),
    (art_jet, GOLD, "UKRAINE",
     ["EUROPE JOINS", "DECEMBER TALKS"],
     "MOSCOW AGREED EUROPE WILL SIT AT THE NEXT PEACE TALKS, "
     "EXPECTED IN EARLY DECEMBER. THE US ALSO CLEARED A $622M "
     "F-16 DEAL, PAID BY FOUR ALLIES."),
]


def build_canvas():
    canvas = Canvas(W, H, PAPER)

    # Masthead.
    canvas.rect(0, 0, W, 112, NAVY)
    canvas.rect(0, 112, W, 4, GOLD)
    draw_centred(canvas, W // 2, 16, "THE WORLD TODAY", 6, WHITE)
    draw_centred(canvas, W // 2, 74, "FRIDAY 27 NOVEMBER 2026", 2, GOLD_LIGHT)
    canvas.rect(0, 116, W, 2, INK)

    # Lead story: Cairo tanker fire.
    lx, ly, lw, lh = 16, 132, 992, 280
    panel(canvas, lx, ly, lw, lh, RED)
    art_flame(canvas, lx + 16, ly + 16, 300, lh - 32)
    tx = lx + 332
    draw_text(canvas, tx, ly + 22, "LEAD - CAIRO, EGYPT", 2, RED)
    draw_text(canvas, tx, ly + 52, "RING ROAD INFERNO:", 4, INK)
    draw_text(canvas, tx, ly + 86, "31 DEAD IN TANKER FIRE", 4, INK)
    draw_wrapped(
        canvas, tx, ly + 132,
        "A FUEL TANKER OVERTURNED ON CAIRO'S RING ROAD AT RUSH HOUR. "
        "THE FIRE ENGULFED 27 VEHICLES AND LEFT 21 INJURED.",
        2, INK, 52, max_lines=3,
    )
    draw_wrapped(
        canvas, tx, ly + 216,
        "PROSECUTORS DETAINED THE DRIVER, 21, WHO SAID HE WAS "
        "WEAVING BETWEEN LANES AT 110 KM/H.",
        2, RED_DARK, 52, max_lines=2,
    )

    # Second row: North Korea, SpaceX, Ibiza.
    for i, (art, accent, kicker, headline, body) in enumerate(ROW2_STORIES):
        story_panel(canvas, 16 + i * 336, 428, 320, 264,
                    art, accent, kicker, headline, body, 92)

    # Third row: Gaza, Ukraine (wider panels).
    for i, (art, accent, kicker, headline, body) in enumerate(ROW3_STORIES):
        story_panel(canvas, 16 + i * 504, 708, 488, 252,
                    art, accent, kicker, headline, body, 64)

    # Footer.
    canvas.rect(0, 976, W, 2, INK)
    draw_centred(
        canvas, W // 2, 986,
        "SIX STORIES, ONE DAY - THE WORLD TODAY - 27 NOVEMBER 2026",
        2, INK,
    )
    return canvas


# ---------------------------------------------------------------------- PNG
def png_bytes(canvas):
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        start = y * W * 3
        raw += canvas.buf[start:start + W * 3]
    body = chunk(b"IHDR", header)
    body += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    body += chunk(b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + body


def resolve_output_dir():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if not os.path.isdir(out):
        os.makedirs(out, exist_ok=True)
    return out


def main():
    out_dir = resolve_output_dir()
    canvas = build_canvas()
    data = png_bytes(canvas)
    if len(data) > 1024 * 1024:
        print("entry.png over 1 MiB: %d bytes" % len(data), file=sys.stderr)
        return 1
    tmp_path = os.path.join(out_dir, ".entry.png.tmp")
    final_path = os.path.join(out_dir, "entry.png")
    with open(tmp_path, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.chmod(tmp_path, 0o644)
    os.replace(tmp_path, final_path)
    os.chmod(final_path, 0o644)
    digest = hashlib.sha256(data).hexdigest()
    print("entry.png %d bytes sha256 %s" % (len(data), digest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
