#!/usr/bin/env python3
"""Draw one 1024x1024 PNG summing up 3 December 2026 world news.

Stdlib only. Renders a light-theme newspaper front page: masthead, lead
story, two obituaries, six numbered sections holding 36 stories in total,
and a "day in numbers" tally strip. Deterministic: same bytes every run.
Writes to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (253, 251, 245)
INK = (18, 18, 18)
RED = (178, 34, 28)
BLUE = (28, 72, 128)
GREY = (110, 108, 100)
LIGHT = (232, 228, 218)
DARKBAR = (32, 32, 32)
GOLD = (176, 132, 32)

# 5x7 bitmap glyphs, rows top to bottom, "1" = filled pixel.
GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
}

# (section title, chip colour, [(number, headline), ...])
SECTIONS = [
    ("EUROPE", RED, [
        (4, "UK ENVOY HOME DAMAGED IN KYIV"),
        (5, "RUBIO WARNS WAR MAY SPILL OVER"),
        (6, "ESTONIA SHUTS RUSSIA BORDER"),
        (7, "EU BOARDS SHADOW-FLEET SHIP"),
        (8, "TUSK: PEGASUS USED TO TAP PHONE"),
    ]),
    ("ASIA-PACIFIC", BLUE, [
        (9, "KIM IN BEIJING FOR STATE VISIT"),
        (10, "XI PLEDGES STRONGER TIES TO KIM"),
        (11, "CHINA TESTED SPACE WEAPON: REPORTS"),
        (12, "CHINA FLIES PAKISTAN'S 1ST ASTRONAUT"),
        (13, "PNG REJECTS BOUGAINVILLE INDEPENDENCE"),
        (14, "EVA AIR RESTORES TAIPEI-DELHI FLIGHTS"),
    ]),
    ("SOUTH ASIA", RED, [
        (15, "DELIMITATION BILL PASSES, 363-166"),
        (16, "33% WOMEN'S QUOTA CLEARS LOK SABHA"),
        (17, "INDIA GDP GROWS 7.9% IN JUL-SEP"),
        (18, "INDIA-NZ TEST DRAWN; SERIES 0-0"),
        (19, "GUKESH DRAWS GAME 7, TRAILS SINDAROV"),
    ]),
    ("AMERICAS", BLUE, [
        (20, "EPSTEIN FILES BILL HEADS TO TRUMP"),
        (21, "US AIR SYSTEM 'FAILING': DUFFY"),
        (22, "LA STORM: LIFE-THREATENING FLOODS"),
        (23, "CANADA HIT BY SUSPECTED CYBERATTACK"),
        (24, "6.8 QUAKE SHAKES SOUTHERN MEXICO"),
        (25, "PARAGUAY EX-FIRST LADY CHARGED"),
    ]),
    ("MIDDLE EAST & AFRICA", RED, [
        (26, "UN PROBE: WAR CRIMES CLAIM IN LEBANON"),
        (27, "ISRAELI STRIKE KILLS 2 MSF STAFF IN GAZA"),
        (28, "BOAT CAPSIZES OFF MAURITANIA; DOZENS DEAD"),
        (29, "DR CONGO HALTS COBALT EXPORTS"),
        (30, "PUTIN MEETS PAKISTAN PM IN MOSCOW"),
    ]),
    ("SCIENCE & MARKETS", BLUE, [
        (31, "'SLOPAGANDA' IS WORD OF THE YEAR"),
        (32, "NASA GROWS FRUIT IN SPACE-LIKE CHAMBERS"),
        (33, "GAIA'S 4TH DATA RELEASE UNVEILED"),
        (34, "'AQUA SPLASH' IS 2027 COLOUR OF YEAR"),
        (35, "BRENT CRUDE ABOVE $96 ON HORMUZ FEARS"),
        (36, "SENSEX FALLS 852; TATA BACKS AIR INDIA"),
    ]),
]


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                i = (yy * self.w + xx) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def circle(self, cx, cy, r, c):
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            for dx, dy in ((x, y), (y, x), (-x, y), (-y, x),
                           (x, -y), (y, -x), (-x, -y), (-y, -x)):
                self.set(cx + dx, cy + dy, c)
            x += 1
            if d > 0:
                y -= 1
                d += 4 * (x - y) + 10
            else:
                d += 4 * x + 6

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s.upper():
            g = GLYPHS.get(ch)
            if g:
                for ry, row in enumerate(g):
                    for rx, bit in enumerate(row):
                        if bit == "1":
                            self.rect(cx + rx * scale, y + ry * scale,
                                      scale, scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale

    def wrap(self, s, scale, max_w):
        words, lines, cur = s.split(), [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def headline(self, x, y, num, s, scale, max_w, color=INK):
        label = "%02d" % num
        self.text(x, y + 1, label, scale, RED)
        num_w = self.text_w(label + " ", scale)
        lines = self.wrap(s, scale, max_w - num_w)
        ly = y
        for line in lines:
            self.text(x + num_w, ly, line, scale, color)
            ly += 9 * scale
        return ly


def png_bytes(cv):
    raw = b"".join(b"\x00" + bytes(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
                    for y in range(cv.h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def draw():
    cv = Canvas(W, H, PAPER)
    m = 28  # margin
    # ---- masthead ----
    cv.hline(m, 22, W - 2 * m, INK, 4)
    cv.text(m, 34, "THE WORLD IN ONE DAY", 4, INK)
    cv.text(m, 66, "THURSDAY 3 DECEMBER 2026", 3, RED)
    cv.text(m, 88, "36 STORIES  *  6 SECTIONS  *  1 DAY", 2, GREY)
    cv.circle(952, 72, 30, BLUE)
    cv.circle(952, 72, 22, BLUE)
    cv.hline(922, 72, 60, BLUE, 2)
    cv.vline(952, 42, 60, BLUE, 2)
    cv.hline(m, 112, W - 2 * m, INK, 2)
    # ---- lead story ----
    cv.text(m, 128, "LEAD STORY  *  EUROPE  *  UKRAINE", 2, RED)
    lead = cv.wrap("DRONES TEAR THROUGH CENTRAL KYIV; 8+ KILLED,", 3, 600)
    lead += cv.wrap("GERMAN EMBASSY HIT", 3, 600)
    ly = 150
    for line in lead:
        cv.text(m, ly, line, 3, INK)
        ly += 30
    cv.text(m, ly + 4, "01  ZELENSKIY: CITY CENTRE AND ENERGY SITES", 2, INK)
    cv.text(m, ly + 22, "    DAMAGED IN OVERNIGHT DRONE SWARM.", 2, INK)
    cv.text(m, ly + 40, "    KYIV APPEALS FOR MORE AIR DEFENCES.", 2, GREY)
    # ---- obituaries box ----
    bx, bw = 668, W - m - 668
    cv.rect(bx, 124, bw, 158, DARKBAR)
    cv.text(bx + 16, 138, "TWO LEGENDS LOST", 2, (240, 220, 180))
    cv.text(bx + 16, 162, "02  WARREN BUFFETT, 96", 2, (255, 255, 255))
    cv.text(bx + 16, 182, "  'ORACLE OF OMAHA',", 2, (210, 210, 210))
    cv.text(bx + 16, 200, "  BERKSHIRE CHIEF, DIES", 2, (210, 210, 210))
    cv.text(bx + 16, 226, "03  MICHAEL CAINE, 93", 2, (255, 255, 255))
    cv.text(bx + 16, 246, "  TWO OSCARS, 160 FILMS,", 2, (210, 210, 210))
    cv.text(bx + 16, 264, "  DIES AT HOME IN LONDON", 2, (210, 210, 210))
    cv.hline(m, 296, W - 2 * m, INK, 2)
    # ---- sections grid: 3 columns, 2 sections each ----
    cols = [(m, [0, 2]), (356, [1, 3]), (684, [4, 5])]
    col_w = 312
    for cx, idxs in cols:
        y = 308
        for si in idxs:
            title, chip, items = SECTIONS[si]
            cv.rect(cx, y, 10, 18, chip)
            cv.text(cx + 16, y + 2, title, 2, INK)
            cv.hline(cx, y + 24, col_w, LIGHT, 2)
            y += 32
            for num, head in items:
                y = cv.headline(cx, y, num, head, 2, col_w)
                y += 4
            y += 6
        if cx < 600:
            cv.vline(cx + col_w + 12, 308, 570, LIGHT, 2)
    cv.hline(m, 890, W - 2 * m, INK, 2)
    # ---- day in numbers: tally bars ----
    cv.text(m, 904, "THE DAY IN NUMBERS", 2, RED)
    counts = [("EUROPE", 6), ("ASIA-PAC", 6), ("S.ASIA", 5),
              ("AMERICAS", 6), ("MIDEAST", 5), ("SCIENCE", 6)]
    bx2, by = m, 930
    for i, (name, n) in enumerate(counts):
        x = bx2 + i * 158
        cv.text(x, by, name, 1, GREY)
        cv.rect(x, by + 14, 130, 10, LIGHT)
        cv.rect(x, by + 14, 130 * n // 6, 10, RED if i % 2 == 0 else BLUE)
        cv.text(x, by + 28, "%d STORIES" % n, 1, INK)
    cv.text(m, 978, "SOURCES: REUTERS, CNN, BBC, THE HINDU, STRAITS TIMES.", 1, GREY)
    cv.text(m, 992, "ALL STORIES FIRST REPORTED 3 DEC 2026 (UTC DAY). CHECKED 3 DEC 2026.", 1, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
