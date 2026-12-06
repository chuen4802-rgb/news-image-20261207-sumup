#!/usr/bin/env python3
"""World News in One Image - Monday 7 December 2026.

A newspaper-style front page drawn with a hand-written 5x7 bitmap font
and a hand-written PNG encoder. Python standard library only: no Pillow,
no numpy, no network, no fonts from disk. Running the program writes one
1024x1024 PNG to /output/entry.png (or $OUTPUT_DIR/entry.png).

Deterministic: the same input always writes byte-identical output.
"""

import binascii
import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (246, 241, 231)   # warm newsprint off-white
INK = (26, 26, 26)        # near-black ink
ACCENT = (139, 30, 30)    # dark red for kickers and rules
GREY = (90, 88, 82)       # muted grey for source lines
SKY = (214, 228, 238)     # pale sky blue for the lead illustration
BUILDING = (58, 63, 68)   # dark grey skyline
SUN = (232, 163, 61)      # amber sun
WINDOW = (240, 214, 120)  # lit windows

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, written as strings of
# '1' (ink) and '0' (paper). Only ASCII is used, so the page stays in one
# small, fully self-contained font.
# ---------------------------------------------------------------------------

FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    'd': ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    'q': ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11110", "01000", "01000", "01001", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}

BLANK = ("00000", "00000", "00000", "00000", "00000", "00000", "00000")


def text_width(text, scale):
    """Pixel width of one line of text at the given scale."""
    return len(text) * 6 * scale - scale


def wrap_text(text, max_chars):
    """Greedy word wrap; returns a list of lines, each <= max_chars."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            if not line:
                line = word
            elif len(line) + 1 + len(word) <= max_chars:
                line = line + " " + word
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


class Canvas:
    """A plain RGB pixel buffer with tiny drawing helpers."""

    def __init__(self, width, height, fill):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)
        r, g, b = fill
        for i in range(0, len(self.pixels), 3):
            self.pixels[i] = r
            self.pixels[i + 1] = g
            self.pixels[i + 2] = b

    def set_pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i], self.pixels[i + 1], self.pixels[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.width + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.pixels[i] = r
                self.pixels[i + 1] = g
                self.pixels[i + 2] = b

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def draw_line(self, x0, y0, x1, y1, color):
        """Bresenham line, used for the little birds in the illustration."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            self.set_pixel(x, y, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def draw_circle(self, cx, cy, radius, color):
        r2 = radius * radius
        for yy in range(cy - radius, cy + radius + 1):
            for xx in range(cx - radius, cx + radius + 1):
                dx = xx - cx
                dy = yy - cy
                if dx * dx + dy * dy <= r2:
                    self.set_pixel(xx, yy, color)

    def draw_char(self, x, y, ch, scale, color, bold=False):
        glyph = FONT.get(ch, BLANK)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    px = x + col * scale
                    py = y + row * scale
                    self.fill_rect(px, py, scale, scale, color)
                    if bold:
                        self.fill_rect(px + 1, py, scale, scale, color)

    def draw_text(self, x, y, text, scale, color, bold=False):
        """Draw one line; returns the x just past the last character."""
        cx = x
        for ch in text:
            self.draw_char(cx, y, ch, scale, color, bold)
            cx += 6 * scale
        return cx

    def draw_text_centered(self, cx, y, text, scale, color, bold=False):
        x = cx - text_width(text, scale) // 2
        self.draw_text(x, y, text, scale, color, bold)
        return x

    def draw_wrapped(self, x, y, text, scale, color, max_width, line_gap=2):
        """Draw wrapped text; returns the y just below the last line."""
        max_chars = max(1, max_width // (6 * scale))
        lines = wrap_text(text, max_chars)
        line_height = 7 * scale + line_gap
        cy = y
        for line in lines:
            self.draw_text(x, cy, line, scale, color)
            cy += line_height
        return cy


def png_bytes(canvas):
    """Encode the canvas as a PNG (colour type 2, 8-bit, filter 0 rows)."""
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)
        start = y * stride
        raw += canvas.pixels[start:start + stride]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data))
        out += kind + data
        out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", compressed)
    png += chunk(b"IEND", b"")
    return png

# ---------------------------------------------------------------------------
# The news. Every story below was checked against reporting published for
# Monday 7 December 2026; the source line on the page names the outlet and
# the date. See SOURCES.md for the full verification notes.
# ---------------------------------------------------------------------------

LEAD = {
    "kicker": "LEAD STORY - MIDDLE EAST",
    "headline": ["ISRAEL STRIKE KILLS", "HAMAS MILITARY CHIEF"],
    "body": (
        "Israel says an overnight strike in Gaza City killed the military "
        "chief of Hamas. Gaza's Civil Defence says at least six people died "
        "in the strike, as talks on a stabilisation force for the enclave "
        "continued."
    ),
    "source": "Source: Associated Press - 7 Dec 2026",
}

STORIES = [
    {
        "kicker": "AFRICA - NIGERIA",
        "headline": "AT LEAST 72 KILLED IN NIGERIA GUN ATTACKS",
        "body": (
            "Gunmen killed at least 72 people in attacks on seven villages "
            "in Plateau State over three days, Amnesty International said. "
            "No group has claimed the raids, which also burned more than "
            "1,000 homes."
        ),
        "source": "Source: Associated Press - 7 Dec 2026",
    },
    {
        "kicker": "UNITED STATES - VISAS",
        "headline": "US OPENS NATIONWIDE H-1B VISA AUDIT",
        "body": (
            "The US Labor Department has opened a nationwide audit of H-1B "
            "visas and green-card PERM hiring to probe possible fraud. "
            "Inspectors will test whether US workers got a fair chance at "
            "the jobs."
        ),
        "source": "Source: US Labor Dept. - 7 Dec 2026",
    },
    {
        "kicker": "BRITAIN - SECURITY",
        "headline": "MI6 CHIEF WARNS OF AI 'CATASTROPHIC RISKS'",
        "body": (
            "Britain's MI6 chief Blaise Metreweli warned at the Doha Forum "
            "that AI brings catastrophic risks and cyber disruption, and "
            "put Russian losses in Ukraine at more than 600,000 troops."
        ),
        "source": "Source: Associated Press - 7 Dec 2026",
    },
    {
        "kicker": "UNITED STATES - POLITICS",
        "headline": "SCHUMER WILL NOT SEEK RE-ELECTION IN 2028",
        "body": (
            "Senate Democratic leader Chuck Schumer said he will not seek "
            "re-election in 2028, days after surviving a challenge to his "
            "leadership. The move opens a race to lead Senate Democrats."
        ),
        "source": "Source: Associated Press - 7 Dec 2026",
    },
]

SPORT = {
    "kicker": "SPORT",
    "headline": "CANADA WIN THIRD CONCACAF WOMEN'S TITLE",
    "body": "Canada beat Jamaica 3-1 to win a third CONCACAF women's title.",
    "source": "Source: The Daily Jagran - 7 Dec 2026",
}

MARGIN = 36
LEFT = MARGIN
RIGHT = WIDTH - MARGIN
COL_GAP = 24
COL_W = (RIGHT - LEFT - COL_GAP) // 2


def draw_rule(canvas, y, thick=2, color=INK):
    canvas.hline(LEFT, y, RIGHT - LEFT, color, thick)


def draw_lead_illustration(canvas, x, y, w, h):
    """A small dawn skyline over Gaza City for the lead story."""
    canvas.fill_rect(x, y, w, h, SKY)
    canvas.draw_circle(x + w - 52, y + 34, 22, SUN)
    # Three little birds, drawn as pairs of short strokes.
    for bx, by in ((x + 40, y + 42), (x + 78, y + 30), (x + 116, y + 52)):
        canvas.draw_line(bx, by, bx + 8, by - 6, INK)
        canvas.draw_line(bx + 8, by - 6, bx + 16, by, INK)
    # Skyline: dark blocks of different heights with lit windows.
    base = y + h - 34
    buildings = [
        (0, 46, 96), (50, 38, 128), (92, 52, 84), (148, 40, 142),
        (192, 48, 100), (244, 40, 120), (288, 44, 88),
    ]
    for bx, bw, bh in buildings:
        canvas.fill_rect(x + bx, base - bh, bw, bh + 34, BUILDING)
        for wy in range(base - bh + 8, base - 6, 14):
            for wx in range(x + bx + 7, x + bx + bw - 6, 12):
                if (wx + wy) % 3 == 0:
                    canvas.fill_rect(wx, wy, 4, 5, WINDOW)
    canvas.fill_rect(x, base, w, 34, BUILDING)
    canvas.draw_text_centered(x + w // 2, y + h - 26, "GAZA CITY",
                              2, PAPER, bold=True)


def draw_story_card(canvas, x, y, w, story):
    """One smaller story card. Returns the y just below the card."""
    cy = y
    canvas.draw_text(x, cy, story["kicker"], 2, ACCENT, bold=True)
    cy += 7 * 2 + 8
    headline_lines = wrap_text(story["headline"], max(1, w // (6 * 3)))
    for line in headline_lines:
        canvas.draw_text(x, cy, line, 3, INK, bold=True)
        cy += 7 * 3 + 5
    cy += 4
    cy = canvas.draw_wrapped(x, cy, story["body"], 2, INK, w, line_gap=2)
    cy += 10
    canvas.draw_text(x, cy, story["source"], 2, GREY)
    return cy + 7 * 2 + 4


def draw_page():
    canvas = Canvas(WIDTH, HEIGHT, PAPER)

    # ---- Masthead -------------------------------------------------------
    canvas.draw_text_centered(WIDTH // 2, 28, "THE WORLD TODAY", 7, INK,
                              bold=True)
    canvas.draw_text_centered(
        WIDTH // 2, 92,
        "MONDAY 7 DECEMBER 2026  |  SIX STORIES FROM AROUND THE WORLD",
        2, INK)
    canvas.hline(LEFT, 118, RIGHT - LEFT, INK, 4)
    canvas.hline(LEFT, 126, RIGHT - LEFT, INK, 1)

    # ---- Lead story -----------------------------------------------------
    lead_y = 140
    text_w = 604
    canvas.draw_text(LEFT, lead_y + 8, LEAD["kicker"], 2, ACCENT, bold=True)
    hy = lead_y + 8 + 14 + 8
    for line in LEAD["headline"]:
        canvas.draw_text(LEFT, hy, line, 4, INK, bold=True)
        hy += 7 * 4 + 6
    body_y = hy + 6
    end_y = canvas.draw_wrapped(LEFT, body_y, LEAD["body"], 2, INK, text_w,
                                line_gap=2)
    canvas.draw_text(LEFT, end_y + 10, LEAD["source"], 2, GREY)
    panel_x = 656
    panel_w = RIGHT - panel_x
    draw_lead_illustration(canvas, panel_x, lead_y + 8, panel_w, 224)
    draw_rule(canvas, 392)

    # ---- Two rows of two stories ---------------------------------------
    row1_y = 404
    draw_story_card(canvas, LEFT, row1_y, COL_W, STORIES[0])
    draw_story_card(canvas, LEFT + COL_W + COL_GAP, row1_y, COL_W, STORIES[1])
    canvas.vline(LEFT + COL_W + COL_GAP // 2, row1_y, 220, INK, 1)
    draw_rule(canvas, 636)

    row2_y = 648
    draw_story_card(canvas, LEFT, row2_y, COL_W, STORIES[2])
    draw_story_card(canvas, LEFT + COL_W + COL_GAP, row2_y, COL_W, STORIES[3])
    canvas.vline(LEFT + COL_W + COL_GAP // 2, row2_y, 220, INK, 1)
    draw_rule(canvas, 880)

    # ---- Sport strip ----------------------------------------------------
    sy = 890
    canvas.draw_text(LEFT, sy, SPORT["kicker"], 2, ACCENT, bold=True)
    canvas.draw_text(LEFT, sy + 20, SPORT["headline"], 3, INK, bold=True)
    canvas.draw_text(LEFT, sy + 48, SPORT["body"], 2, INK)
    canvas.draw_text(LEFT, sy + 68, SPORT["source"], 2, GREY)

    # ---- Footer ---------------------------------------------------------
    canvas.hline(LEFT, 982, RIGHT - LEFT, INK, 1)
    canvas.draw_text_centered(
        WIDTH // 2, 992,
        "All stories reported on Monday 7 December 2026 - see SOURCES.md",
        2, GREY)
    return canvas


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    # Only ever remove entries inside the output directory, never the
    # directory itself (the scorer mounts /output).
    if os.path.exists(target):
        os.remove(target)
    canvas = draw_page()
    data = png_bytes(canvas)
    with open(target, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (target, len(data), WIDTH, HEIGHT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
