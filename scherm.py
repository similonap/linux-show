"""
scherm.py - de ANSI-art engine van KERNEL PANIEK!

Een 'Doek' is een raster van cellen (teken, voorgrond, achtergrond).
Een 'Beeld' stuurt enkel de VERSCHILLEN met het vorige beeld door, zodat ook
dertig studenten tegelijk via telnet een vlot bewegend scherm krijgen.

Alle tekens zitten in de oude DOS-codepage 437: net zoals op een echte BBS.
"""

import math
import random
import re

# --------------------------------------------------------------------------
#  KLEUREN (256-kleuren-index; we mijden 0-15 want die hangen af van het thema)
# --------------------------------------------------------------------------
ZWART, WIT = 16, 231
GRIJS, DONKER, NACHT = 247, 240, 234
ROOD, ORANJE, GEEL, GROEN = 196, 208, 226, 46
CYAAN, BLAUW, PAARS, ROZE = 51, 33, 129, 201

VUUR = [52, 88, 124, 160, 196, 202, 208, 214, 220, 226, 227, 228, 230]
IJS = [17, 18, 19, 20, 21, 27, 33, 39, 45, 51, 87, 123, 159, 195]
NEON = [53, 54, 55, 91, 92, 128, 163, 199, 205, 211, 218, 225]
ZUUR = [22, 28, 34, 40, 46, 82, 118, 154, 190, 226]
GOUD = [94, 130, 136, 172, 178, 214, 220, 221, 227, 229, 230]
REGENBOOG = [196, 202, 208, 214, 220, 226, 190, 154, 118, 82, 46, 47, 48, 49,
             50, 51, 45, 39, 33, 27, 21, 57, 93, 129, 165, 201, 200, 199, 198, 197]

# De vier antwoordkleuren: (letter, symbool, kleur, licht, donker)
ANTWOORD = [
    ("A", "▲", 160, 203, 88),
    ("B", "♦", 26, 75, 18),
    ("C", "○", 130, 221, 94),
    ("D", "■", 28, 83, 22),
]


def _rgb(i):
    if i < 16:
        return DOS_RGB[i]
    if i >= 232:
        g = 8 + (i - 232) * 10
        return (g, g, g)
    i -= 16
    trap = (0, 95, 135, 175, 215, 255)
    return (trap[i // 36], trap[i // 6 % 6], trap[i % 6])


DOS_RGB = [(0, 0, 0), (170, 0, 0), (0, 170, 0), (170, 85, 0), (0, 0, 170),
           (170, 0, 170), (0, 170, 170), (170, 170, 170), (85, 85, 85),
           (255, 85, 85), (85, 255, 85), (255, 255, 85), (85, 85, 255),
           (255, 85, 255), (85, 255, 255), (255, 255, 255)]


def _dichtst(i, aantal):
    r, g, b = _rgb(i)
    return min(range(aantal), key=lambda k: (DOS_RGB[k][0] - r) ** 2
               + (DOS_RGB[k][1] - g) ** 2 + (DOS_RGB[k][2] - b) ** 2)


NAAR16 = [_dichtst(i, 16) for i in range(256)]
NAAR8 = [_dichtst(i, 8) for i in range(256)]
NAAR8[26] = NAAR16[26] = 4            # antwoord B moet ook in 16 kleuren blauw blijven

# Tekens die Python niet naar cp437 omzet, of die een terminal zouden verstoren.
DOS_VERVANG = str.maketrans({
    "▲": "^", "▼": "v", "►": ">", "◄": "<", "♦": "*", "♥": "*", "♣": "*",
    "♠": "*", "○": "o", "•": "·", "♪": "!", "♫": "!", "↑": "^", "↓": "v",
    "→": ">", "←": "<", "“": "«", "”": "»", "‘": "'", "’": "'", "…": ".",
    "É": "E", "Ë": "E",
})


# --------------------------------------------------------------------------
#  HET DOEK
# --------------------------------------------------------------------------
class Doek:
    """Tekenoppervlak. (ox, oy) verschuift alles: zo staat het podium centraal."""

    def __init__(self, w, h, cel=(" ", 231, 16)):
        self.w, self.h = w, h
        self.ox = self.oy = 0
        self.r = [[cel] * w for _ in range(h)]

    def podium(self, w=80, h=24):
        self.ox, self.oy = max(0, (self.w - w) // 2), max(0, (self.h - h) // 2)

    def vol(self):
        self.ox = self.oy = 0

    def zet(self, x, y, teken, fg, bg=None):
        x += self.ox
        y += self.oy
        if 0 <= y < self.h and 0 <= x < self.w:
            rij = self.r[y]
            rij[x] = (teken, fg, rij[x][2] if bg is None else bg)

    def tekst(self, x, y, s, fg=WIT, bg=None):
        y += self.oy
        if not 0 <= y < self.h:
            return
        rij = self.r[y]
        for i, t in enumerate(s, int(x) + self.ox):
            if 0 <= i < self.w:
                rij[i] = (t, fg, rij[i][2] if bg is None else bg)

    def midden(self, y, s, fg=WIT, bg=None, x=0, w=80):
        self.tekst(x + (w - len(s)) // 2, y, s, fg, bg)

    def regenboog(self, x, y, s, t, ramp=REGENBOOG, bg=None, stap=1):
        for i, c in enumerate(s):
            self.zet(x + i, y, c, ramp[int(i * stap - t * 12) % len(ramp)], bg)

    def vul(self, x, y, w, h, teken=" ", fg=WIT, bg=ZWART):
        x += self.ox
        y += self.oy
        x2 = min(self.w, x + w)
        x = max(0, x)
        if x2 <= x:
            return
        rij = [(teken, fg, bg)] * (x2 - x)
        for j in range(max(0, y), min(self.h, y + h)):
            self.r[j][x:x2] = rij

    def schaduw(self, x, y, w, h):
        """Klassieke DOS-schaduw rechts en onder een venster."""
        for j in range(y + 1, y + h + 1):
            for i in ((x + w, x + w + 1) if j < y + h else range(x + 2, x + w + 2)):
                a, b = i + self.ox, j + self.oy
                if 0 <= a < self.w and 0 <= b < self.h:
                    self.r[b][a] = (self.r[b][a][0], 236, ZWART)

    def kader(self, x, y, w, h, fg=WIT, bg=ZWART, titel=None, stijl="dubbel",
              titelfg=None, vul=True):
        lb, rb, lo, ro, hz, vt = {
            "dubbel": "╔╗╚╝═║", "enkel": "┌┐└┘─│", "blok": "██▀▀▀█"}[stijl]
        if vul:
            self.vul(x, y, w, h, " ", fg, bg)
        self.tekst(x, y, lb + (hz if stijl != "blok" else "▀") * (w - 2) + rb, fg, bg)
        self.tekst(x, y + h - 1, lo + (hz if stijl != "blok" else "▄") * (w - 2) + ro, fg, bg)
        for j in range(y + 1, y + h - 1):
            self.zet(x, j, vt, fg, bg)
            self.zet(x + w - 1, j, vt, fg, bg)
        if titel:
            self.tekst(x + 2, y, "╡ %s ╞" % titel if stijl == "dubbel" else "┤ %s ├" % titel,
                       titelfg or fg, bg)


# --------------------------------------------------------------------------
#  VAN DOEK NAAR TERMINAL
# --------------------------------------------------------------------------
RIJK, SIMPEL, DOS = "rijk", "simpel", "dos"
MODI = [RIJK, SIMPEL, DOS]
MODUSNAAM = {RIJK: "UTF-8 · 256 KLEUREN", SIMPEL: "UTF-8 · 16 KLEUREN",
             DOS: "DOS CP437 · 16 KLEUREN"}

_sgr = {}


def sgr(modus, fg, bg, leeg=False):
    sleutel = (modus, fg, bg, leeg)
    uit = _sgr.get(sleutel)
    if uit is None:
        if modus == RIJK:
            uit = "\x1b[0;38;5;%d;48;5;%dm" % (fg, bg)
        else:
            f, b = NAAR16[fg], NAAR8[bg]
            if f == b and fg != bg and not leeg:    # anders wordt tekst onzichtbaar
                f = 0 if sum(DOS_RGB[b]) > 380 else 15
            uit = "\x1b[0;%s%d;%dm" % ("1;" if f > 7 else "", 30 + f % 8, 40 + b)
        _sgr[sleutel] = uit
    return uit


class Beeld:
    def __init__(self, modus=RIJK):
        self.modus = modus
        self.vorig = None

    def start(self):
        self.vorig = None
        if self.modus == DOS:
            return b"\x1b[0m\x1b[2J"
        return b"\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[0m\x1b[2J"

    def stop(self):
        if self.modus == DOS:
            return b"\x1b[0m\x1b[2J\x1b[H"
        return b"\x1b[0m\x1b[2J\x1b[?7h\x1b[?25h\x1b[?1049l"

    def frame(self, doek):
        uit = []
        vorig = self.vorig
        if vorig and (len(vorig) != doek.h or len(vorig[0]) != doek.w):
            vorig = None
            uit.append("\x1b[0m\x1b[2J")
        modus = self.modus
        fg = bg = None
        laatste = doek.h - 1
        for y, rij in enumerate(doek.r):
            oud = vorig[y] if vorig else None
            if oud == rij:
                continue
            n = doek.w - (1 if y == laatste else 0)   # hoekje rechtsonder doet scrollen
            x = 0
            while x < n:
                if oud and rij[x] == oud[x]:
                    x += 1
                    continue
                uit.append("\x1b[%d;%dH" % (y + 1, x + 1))
                gelijk = 0
                while x < n and gelijk < 5:
                    c = rij[x]
                    gelijk = gelijk + 1 if oud and c == oud[x] else 0
                    if c[1] != fg or c[2] != bg:
                        if not (c[0] == " " and c[2] == bg):
                            fg, bg = c[1], c[2]
                            uit.append(sgr(modus, fg, bg, c[0] in "█▓▒░▄▀"))
                    uit.append(c[0])
                    x += 1
        self.vorig = doek.r
        if not uit:
            return b""
        s = "".join(uit)
        if modus == DOS:
            return s.translate(DOS_VERVANG).encode("cp437", "replace")
        return s.encode("utf-8", "replace")


# --------------------------------------------------------------------------
#  PIXELFONT 5x5, proportioneel
# --------------------------------------------------------------------------
_FONT = {
    "A": ".###.|##.##|#####|##.##|##.##", "B": "####.|##.##|####.|##.##|####.",
    "C": ".####|##...|##...|##...|.####", "D": "####.|##.##|##.##|##.##|####.",
    "E": "#####|##...|####.|##...|#####", "F": "#####|##...|####.|##...|##...",
    "G": ".####|##...|##.##|##.##|.####", "H": "##.##|##.##|#####|##.##|##.##",
    "I": "##|##|##|##|##", "J": "...##|...##|...##|##.##|.###.",
    "K": "##.##|##.#.|####.|##.#.|##.##", "L": "##...|##...|##...|##...|#####",
    "M": "#...#|##.##|#####|##.##|##.##", "N": "##..#|###.#|#####|##.##|##..#",
    "O": ".###.|##.##|##.##|##.##|.###.", "P": "####.|##.##|####.|##...|##...",
    "Q": ".###.|##.##|##.##|##.#.|.##.#", "R": "####.|##.##|####.|##.#.|##.##",
    "S": ".####|##...|.###.|...##|####.", "T": "######|..##..|..##..|..##..|..##..",
    "U": "##.##|##.##|##.##|##.##|.###.", "V": "##.##|##.##|##.##|.###.|..#..",
    "W": "##..##|##..##|##.###|######|.#..#.", "X": "##.##|.###.|..#..|.###.|##.##",
    "Y": "##.##|##.##|.###.|..#..|..#..", "Z": "#####|...##|.###.|##...|#####",
    "0": ".###.|##.##|##.##|##.##|.###.", "1": ".##|###|.##|.##|.##",
    "2": "####.|...##|.###.|##...|#####", "3": "####.|...##|.###.|...##|####.",
    "4": "##.##|##.##|#####|...##|...##", "5": "#####|##...|####.|...##|####.",
    "6": ".###.|##...|####.|##.##|.###.", "7": "#####|...##|..##.|.##..|.##..",
    "8": ".###.|##.##|.###.|##.##|.###.", "9": ".###.|##.##|.####|...##|.###.",
    "!": "##|##|##|..|##", "?": "####.|...##|.##..|.....|.##..", ".": "..|..|..|..|##",
    ":": "..|##|..|##|..", "-": "....|....|####|....|....", "_": ".....|.....|.....|.....|#####",
    "+": "......|..##..|######|..##..|......", "#": ".#.#.|#####|.#.#.|#####|.#.#.",
    "$": ".####|#.#..|.###.|..#.#|####.", "/": "...#|..#.|..#.|.#..|#...",
    "*": ".....|#.#.#|.###.|#.#.#|.....", " ": "...|...|...|...|...",
    "%": "##..#|...#.|..#..|.#...|#..##", "'": "##|##|..|..|..", "=": "....|####|....|####|....",
    "&": ".##..|#..#.|.##.#|#..#.|.##.#",
}
FONT = {k: v.split("|") for k, v in _FONT.items()}


def _pixels(s):
    """Zet tekst om naar 5 strings van pixels."""
    rijen = ["", "", "", "", ""]
    for i, c in enumerate(s.upper()):
        glyph = FONT.get(c, FONT["?"])
        for j in range(5):
            rijen[j] += ("." if i else "") + glyph[j]
    return rijen


def breedte(s, schaal=1):
    return len(_pixels(s)[0]) * schaal


def mega(d, x, y, s, ramp, t=0.0, schaal=2, schaduw=53, glans=True, golf=0.0, rand=False):
    """Reuzeletters: elke pixel is `schaal` kolommen breed en 1 rij hoog.
    Het kleurverloop gebruikt halve blokken, dus 10 tinten op 5 rijen.
    golf = letters dansen op en neer, rand = zwarte omtrek voor drukke achtergronden."""
    px = _pixels(s)
    n = len(ramp)
    straal = (t * 45) % (len(px[0]) * schaal + 130) - 10
    dy = [0] * len(px[0])
    if golf:
        dy = []
        for i, c in enumerate(s):
            dy += [int(round(math.sin(t * 4 + i * .9) * golf))] * (len(FONT.get(c.upper(), FONT["?"])[0]) + 1)
    if rand:
        for j in range(5):
            for i, p in enumerate(px[j]):
                if p == "#":
                    for b in range(-1, 3):
                        d.tekst(x + i * schaal - 2, y + j + dy[i] + b, " " * (schaal + 5), WIT, ZWART)
    if schaduw is not None:
        for j in range(5):
            for i, p in enumerate(px[j]):
                if p == "#":
                    for k in range(schaal):
                        d.zet(x + i * schaal + k + 1, y + j + dy[i] + 1, "▒", schaduw, ZWART)
    for j in range(5):
        for i, p in enumerate(px[j]):
            if p != "#":
                continue
            for k in range(schaal):
                kx = i * schaal + k
                if glans and 0 <= straal - kx - j * 2 < 5:
                    a = b = WIT
                else:
                    a = ramp[min(n - 1, n - 1 - int(j * 2 * (n - 1) / 10))]
                    b = ramp[max(0, n - 1 - int((j * 2 + 1) * (n - 1) / 10))]
                d.zet(x + kx, y + j + dy[i], "▀", a, b)


def half(d, x, y, s, kleur, bg=None, t=None):
    """Halve-blok-letters, 3 rijen hoog. kleur = index of kleurenlijst."""
    px = _pixels(s) + ["." * breedte(s)]
    for j in range(3):
        for i in range(len(px[0])):
            b, o = px[j * 2][i] == "#", px[j * 2 + 1][i] == "#"
            if not (b or o):
                continue
            k = kleur if isinstance(kleur, int) else kleur[int(i * .5 - (t or 0) * 14) % len(kleur)]
            d.zet(x + i, y + j, "█" if b and o else "▀" if b else "▄", k, bg)


def half_midden(d, y, s, kleur, bg=None, t=None, x=0, w=80):
    half(d, x + (w - breedte(s)) // 2, y, s, kleur, bg, t)


# --------------------------------------------------------------------------
#  TUX, UW PRESENTATOR (16x20 pixels, halve blokken, met glitterpak)
# --------------------------------------------------------------------------
_TUX = """
.....KKKKKK.....
....KKKKKKKK....
...KKKKKKKKKK...
...KWWWKKWWWK...
...KWPWKKWPWK...
...KWWYYYYWWK...
...KKYYYYYYKK...
...KKKMMMMKKK...
....KRRKKRRK....
...GGRRRRRRGG...
..GGGRRWWRRGGG..
.GGGWWWWWWWWGGG.
.GGWWWWZZWWWWGG.
GGGWWWWWWWWWWGGG
GGGWWWWZZWWWWGGG
GG.WWWWWWWWWW.GG
...GWWWWWWWWG...
..OOOGWWWWGOOO..
.OOOOOGGGGOOOOO.
.OOOOO....OOOOO.
""".strip().split("\n")


# In kerstmodus: de bovenste vier pixelrijen worden een muts (H = rood, B = bont).
_MUTS = """
.....HHHHHH.BB..
....HHHHHHHHBB..
...BBBBBBBBBB...
...KKKKKKKKKK...
""".strip().split("\n")


def tux(d, x, y, t, praat=False, stemming="blij", spring=False):
    """Tekent Tux op 16 kolommen x 10 rijen."""
    pal = {"K": 238, "W": 255, "P": 16, "Y": 220, "O": 214, "R": 34 if kerst else 196, "Z": 16,
           "H": 160, "B": 255}
    sprite = _MUTS + _TUX[4:] if kerst else _TUX
    glitter, pak = ((231, 226, 217), (124, 160)) if kerst else ((225, 213, 171), (92, 91))
    knipper = (t % 3.7) < .15
    mond = praat and int(t * 9) % 2
    if spring:
        y -= int(abs(math.sin(t * 7)) * 1.9)
    if stemming == "droef":
        pal["R"] = 21
    for j in range(10):
        for i in range(16):
            k = []
            for rij in (j * 2, j * 2 + 1):
                p = sprite[rij][i]
                if p == ".":
                    k.append(None)
                elif p == "M":
                    k.append(88 if mond else 172)
                elif p == "P" and knipper:
                    k.append(250)
                elif p == "G":
                    g = (i * 7 + rij * 13 + int(t * 6) * 5) % 11
                    k.append(glitter[g] if g < 3 else pak[(i + rij) % 2])
                else:
                    k.append(pal[p])
            a, b = k
            if a is None and b is None:
                continue
            if a is not None and b is not None:
                d.zet(x + i, y + j, "▀", a, b)
            elif b is None:
                d.zet(x + i, y + j, "▀", a)
            else:
                d.zet(x + i, y + j, "▄", b)


def breek(s, w):
    """Woordafbreking."""
    uit, rij = [], ""
    for woord in s.split():
        if rij and len(rij) + 1 + len(woord) > w:
            uit.append(rij)
            rij = woord
        else:
            rij = (rij + " " + woord).strip()
    return uit + [rij] if rij else uit


def ballon(d, x, y, w, s, pijl="links", typ=None):
    """Tekstballon; typ = aantal reeds 'uitgesproken' letters."""
    regels = breek(s, w - 4)
    h = len(regels) + 2
    d.schaduw(x, y, w, h)
    d.kader(x, y, w, h, 16, 255, stijl="enkel")
    over = 10 ** 6 if typ is None else int(typ)
    for j, r in enumerate(regels):
        d.tekst(x + 2, y + 1 + j, r[:max(0, over)], 16, 255)
        over -= len(r)
    if pijl == "links":
        d.zet(x - 1, y + h // 2, "◄", 255)
    elif pijl == "rechts":
        d.zet(x + w, y + h // 2, "►", 255)
    return h


# --------------------------------------------------------------------------
#  DEMOSCENE-EFFECTEN
# --------------------------------------------------------------------------
_SIN = [int(127 + 127 * math.sin(i * math.pi / 128)) for i in range(256)]


def _plasma_lut(ramp):
    n = len(ramp) * 2 - 2
    lijn = ramp + ramp[-2:0:-1]
    lut = []
    for i in range(256):
        f = i / 256 * n
        k, rest = int(f), f % 1
        lut.append(("█▓▒░"[int((1 - rest) * 3.99)] if rest else "█", lijn[(k + 1) % n], lijn[k]))
        lut[-1] = (" ░▒▓"[int(rest * 4)], lijn[(k + 1) % n], lijn[k])
    return lut


PLASMA = {
    "paars": _plasma_lut([16, 16, 17, 53, 54, 55]),
    "blauw": _plasma_lut([16, 16, 17, 18, 19]),
    "rood": _plasma_lut([16, 16, 52, 52, 88]),
    "groen": _plasma_lut([16, 16, 22, 22, 23]),
    "goud": _plasma_lut([16, 52, 94, 130, 136]),
}


def plasma(d, t, kleur="paars"):
    lut = PLASMA[kleur]
    a, b, c = int(t * 23), int(t * 31), int(t * 17)
    xs = [_SIN[(x * 4 + a) & 255] for x in range(d.w)]
    for y in range(d.h):
        ya = _SIN[(y * 9 + b) & 255]
        yb = y * 6 - c
        d.r[y] = [lut[(v + ya + _SIN[(x * 3 + yb) & 255]) & 255] for x, v in enumerate(xs)]


def sterren(d, t, n=70, zaad=7, snel=1.0):
    rnd = random.Random(zaad)
    for i in range(n):
        laag = 1 + i % 3
        x = (rnd.random() * d.w - t * laag * 4 * snel) % d.w
        y = rnd.randrange(d.h)
        d.r[y][int(x)] = ("·•*"[laag - 1] if laag < 3 else "·", (238, 244, 255)[laag - 1], d.r[y][int(x)][2])


def koper(d, t, ramps=(VUUR, IJS, NEON, ZUUR), donker=False):
    """Copper bars, rechtstreeks van de Amiga."""
    for i, ramp in enumerate(ramps):
        mid = d.h / 2 + math.sin(t * 1.3 + i * .9) * d.h * .46
        for j in range(-2, 3):
            y = int(mid + j)
            if 0 <= y < d.h:
                k = ramp[int((1 - abs(j) / 3) * (len(ramp) - 1) * (.35 if donker else .8))]
                k2 = ramp[int((1 - abs(j + .5) / 3) * (len(ramp) - 1) * (.35 if donker else .8))]
                d.r[y] = [("▀", k, k2)] * d.w


def lampjes(d, t, x=0, y=0, w=None, h=None, kleuren=None):
    """Rand van lopende gloeilampen, zoals rond elk fatsoenlijk spelprogramma."""
    kleuren = kleuren or ((196, 40, 226) if kerst else (226, 208, 238))
    w, h = w or d.w, h or d.h
    omtrek = [(x + i, y) for i in range(0, w, 2)] + [(x + w - 1, y + j) for j in range(1, h)] \
        + [(x + i, y + h - 1) for i in range(w - 3, -1, -2)] + [(x, y + j) for j in range(h - 2, 0, -1)]
    s = int(t * 7)
    for i, (a, b) in enumerate(omtrek):
        d.zet(a, b, "■" if (i + s) % 3 else "•", kleuren[(i + s) % 3], ZWART)


def confetti(d, t, n=60, zaad=3):
    rnd = random.Random(zaad)
    for i in range(n):
        x0, snel, f = rnd.random() * d.w, 5 + rnd.random() * 9, rnd.random() * 6
        y = (t * snel + rnd.random() * d.h) % (d.h + 2) - 1
        x = x0 + math.sin(t * 3 + f) * 2
        if 0 <= int(y) < d.h and 0 <= int(x) < d.w:
            cel = d.r[int(y)][int(x)]
            d.r[int(y)][int(x)] = ("▀▄■♦"[(i + int(t * 6)) % 4], REGENBOOG[i * 7 % 30], cel[2])


def vuurwerk(d, t, zaad=1, tempo=.55):
    for k in range(int(t / tempo), max(-1, int(t / tempo) - 5), -1):
        leeft = t - k * tempo
        rnd = random.Random(zaad * 1000 + k)
        cx, cy = rnd.uniform(.1, .9) * d.w, rnd.uniform(.12, .5) * d.h
        kleur = REGENBOOG[rnd.randrange(30)]
        if leeft < .5:                                   # vuurpijl stijgt op
            y = int(d.h - (d.h - cy) * leeft / .5)
            for s in range(3):
                if 0 <= y + s < d.h:
                    cel = d.r[y + s][int(cx)]
                    d.r[y + s][int(cx)] = ("│", (231, 214, 130)[s], cel[2])
            continue
        a = leeft - .5
        if a > 1.8:
            continue
        for i in range(30):
            hoek, v = i / 30 * math.tau, rnd.uniform(7, 15)
            x = int(cx + math.cos(hoek) * v * 2 * (1 - math.exp(-a * 2)))
            y = int(cy + math.sin(hoek) * v * (1 - math.exp(-a * 2)) * .8 + a * a * 2.2)
            if 0 <= x < d.w and 0 <= y < d.h:
                d.r[y][x] = ("█*+·"[min(3, int(a * 2.3))], WIT if a < .2 else kleur if a < 1.3 else 240,
                             d.r[y][x][2])


def ruis(d, t, sterkte, kleur=ROOD):
    """Statische storing: fout antwoord!"""
    rnd = random.Random(int(t * 15))
    for _ in range(int(d.w * d.h * sterkte)):
        x, y = rnd.randrange(d.w), rnd.randrange(d.h)
        d.r[y][x] = (rnd.choice("░▒▓█▄▀#$%&@!"), rnd.choice((kleur, 88, 231)), ZWART)


def scroller(d, y, s, t, w=None, ramp=REGENBOOG, bg=ZWART, x=0, snel=13):
    w = w or d.w
    s = s + "   "
    p = int(t * snel)
    for i in range(w):
        d.zet(x + i, y, s[(p + i) % len(s)], ramp[int(i * .4 + t * 9) % len(ramp)], bg)


# --------------------------------------------------------------------------
#  KERSTMODUS (enkel visueel: --kerst of toets X)
# --------------------------------------------------------------------------
kerst = False

# Enkel sierkleuren. VUUR, GOUD en ZUUR (de tijdbalk) en de antwoordkleuren hebben een
# betekenis en blijven dus gelijk. Elk verloop moet even lang zijn als het origineel.
_KERSTVERLOPEN = [
    (NEON, [22, 28, 28, 88, 124, 160, 196, 203, 210, 217, 224, 231]),
    (REGENBOOG, ([196] * 6 + [231] * 4 + [40] * 6 + [231] * 4 + [220] * 6 + [231] * 4)),
]
_GEWOON = [(ramp, ramp[:]) for ramp, _ in _KERSTVERLOPEN]
_PLASMA_PAARS = PLASMA["paars"]
_PLASMA_KERST = _plasma_lut([22, 22, 16, 16, 52, 88])


def zet_kerst(aan):
    """Past de verlopen ter plaatse aan, zodat alle schermen meteen meevolgen."""
    global kerst
    kerst = aan
    for ramp, kleuren in _KERSTVERLOPEN if aan else _GEWOON:
        ramp[:] = kleuren
    PLASMA["paars"] = _PLASMA_KERST if aan else _PLASMA_PAARS


def sneeuw(d, t, n=None):
    """Vallende vlokken over de achtergrond; teken dit voor de tekst, dan blijft die leesbaar."""
    rnd = random.Random(12)
    for i in range(n or d.w * d.h // 50):
        laag = i % 3
        x = int(rnd.random() * d.w + math.sin(t * .7 + i) * 1.6) % d.w
        y = int(rnd.random() * d.h + t * (1.2 + laag)) % d.h
        d.r[y][x] = ("·•*"[laag], (248, 252, 231)[laag], d.r[y][x][2])


_BOOM = (3, 5, 7, 5, 9, 11)              # breedte per rij takken


def kerstboom(d, x, y, t):
    """Kerstboom met knipperende lampjes, 11 kolommen x 8 rijen."""
    d.zet(x + 5, y, "♦", GEEL if int(t * 2) % 2 else 230)
    for j, w in enumerate(_BOOM):
        for i in range(w):
            a = x + 5 - w // 2 + i
            if i in (0, w - 1):
                d.zet(a, y + 1 + j, "▀", WIT, 28)      # sneeuw op de takken
            elif (i * 3 + j * 5) % 7 == 0:
                d.zet(a, y + 1 + j, "•", (196, 226, 51, 213)[(i + j + int(t * 1.5)) % 4], 22)
            else:
                d.zet(a, y + 1 + j, "▒", 28, 22)
    d.tekst(x + 4, y + 7, "███", 94)


def sneeuwlandschap(d, t, vrij):
    """Sneeuwduinen onder het podium en een boom in elke zijmarge van minstens `vrij` kolommen."""
    ruimte = max(0, min(3, d.h - d.oy - 25))
    ox, oy = d.ox, d.oy
    d.vol()
    if vrij >= 11:
        for x in ((vrij - 11) // 2, d.w - vrij + (vrij - 11) // 2):
            kerstboom(d, x, d.h - 8 - max(0, ruimte - 1), t)
    for x in range(d.w if ruimte else 0):
        hoog = ruimte * (.65 + .35 * math.sin(x * .09 + 1) * math.cos(x * .037))
        for j in range(ruimte):
            if hoog > j + .5:
                d.zet(x, d.h - 1 - j, "█", 255, 255)
            elif hoog > j:
                d.zet(x, d.h - 1 - j, "▄", 255)
    d.ox, d.oy = ox, oy


# Overgangen: per cel een drempel 0..1; zodra de voortgang erover gaat, klapt de cel om.
_drempels = {}
OVERGANGEN = ["jaloezie", "oplossen", "diagonaal", "iris", "tanden"]


def _drempel(soort, w, h):
    sl = (soort, w, h)
    if sl not in _drempels:
        rnd = random.Random(5)
        f = {
            "jaloezie": lambda x, y: (x % 10) / 10,
            "oplossen": lambda x, y: rnd.random(),
            "diagonaal": lambda x, y: (x + y * 2) / (w + h * 2),
            "iris": lambda x, y: math.hypot(x - w / 2, (y - h / 2) * 2) / math.hypot(w / 2, h),
            "tanden": lambda x, y: x / w if y % 2 else 1 - x / w,
        }[soort]
        if len(_drempels) > 60:
            _drempels.clear()
        _drempels[sl] = [[f(x, y) * .85 for x in range(w)] for y in range(h)]
    return _drempels[sl]


def overgang(oud, nieuw, p, soort):
    """Mengt het oude beeld (rijen) met het nieuwe doek; p gaat van 0 naar 1."""
    if len(oud) != nieuw.h or len(oud[0]) != nieuw.w:
        return
    dr = _drempel(soort, nieuw.w, nieuw.h)
    rand = ("▓", 231, 196 if kerst else 201)
    for y in range(nieuw.h):
        nieuw.r[y] = [n if g < p - .1 else rand if g < p else o
                      for n, o, g in zip(nieuw.r[y], oud[y], dr[y])]


# --------------------------------------------------------------------------
#  CODE MET KLEURTJES
# --------------------------------------------------------------------------
_KEY = re.compile(r"\b(if|then|else|elif|fi|case|in|esac|while|until|for|do|done|function|"
                  r"break|continue|exit|echo|read|export|alias|cd|ls|cp|rm|mkdir|touch|cat|"
                  r"chmod|chown|tput|tar|nano|more|grep|sudo|clear)\b")
_VAR = re.compile(r"\$\{\w+\}|\$\w+|\$\(\(|\$\(")
_STR = re.compile(r"\"[^\"]*\"?|'[^']*'?|“[^”]*”?")


def kleurcode(regel):
    """Geeft per teken een kleur terug."""
    k = [252] * len(regel)

    def verf(m, kleur):
        for i in range(m.start(), m.end()):
            k[i] = kleur
    if regel.startswith(("bash:", "./", "touch:", "mkdir:")) and ": " in regel:
        return [210] * len(regel)                       # foutmelding
    for m in _KEY.finditer(regel):
        verf(m, 87)
    for m in _STR.finditer(regel):
        verf(m, 222)
    enkel = [m.span() for m in _STR.finditer(regel) if m.group().startswith("'")]
    for m in _VAR.finditer(regel):
        if not any(a <= m.start() < b for a, b in enkel):
            verf(m, 120)
    m = re.search(r"(^|\s)#.*", regel)
    if m:
        verf(m, 244)
    if regel.startswith("$ "):
        k[0] = 201
    return k
