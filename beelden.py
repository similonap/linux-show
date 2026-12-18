"""
beelden.py - alle schermen van de show, voor de beamer en voor de telnet-kandidaten.

Het podium is altijd 80x24. Is de terminal groter, dan vullen plasma en lampjes de rest.
"""

import math
import time

import scherm as S
from spel import JOKER_STRAF
from scherm import (ANTWOORD, CYAAN, DONKER, GEEL, GOUD, GRIJS, GROEN, IJS, NACHT, NEON, REGENBOOG,
                    ROOD, VUUR, WIT, ZUUR, ZWART, ballon, half, half_midden, kleurcode, mega, tux)

GRAPPEN = [
    "Er zijn 10 soorten mensen: zij die binair kennen en zij die het niet kennen.",
    "Mijn vrouw vroeg: praat eens proper. Ik zei: rm -rf vuilnis/",
    "Ik ken een grap over /dev/null, maar niemand hoort hem ooit.",
    "Waarom slaapt een pinguin goed? Hij gebruikt altijd sleep 28800.",
    "Waarom verliet bash het feestje? Het zag een exit.",
    "Een shell script loopt een bar binnen. bar: command not found",
    "Ik had een grap over chmod, maar je hebt geen rechten.",
    "Volgende grap komt met until. Blijf dus wachten...",
    "Hoeveel vi-gebruikers zijn er nog binnen? Allemaal. Ze raken er niet uit.",
    "Wie goed doet, goed vindt. Wie find doet, vindt ook.",
]

SCROLL = ("*** KERNEL PANIEK! *** de enige quiz waar je mag inloggen zonder wachtwoord *** greetz aan: "
          "Linus, Richard, Ken, Dennis en iedereen die zijn fi vergeten is *** geen Windows gebruikt tijdens "
          "het maken van deze show *** speciale dank aan nano, sorry vi *** vergeet je spaties niet rond [ en ] "
          "*** SPATIE = TOETER *** chmod +x jezelf en doe mee! *** ")

JUICH = ["AMAI! GOE BEZIG!", "ROOT-WAARDIG!", "EXIT STATUS 0!", "SUDO GENIAAL!", "TUX KLAPT VLEUGELS!",
         "COMPILED WITHOUT WARNINGS!", "100% UITVOERBAAR!"]

PANIEK = [
    ["Kernel panic - not syncing: antwoord klopt niet",
     "CPU: 0 PID: 1 Comm: student Tainted: G  SLAAP",
     "---[ end Kernel panic ]---"],
    ["Segmentation fault (hersenen dumped)", "Herstart brein met: sudo koffie --now"],
    ["bash: juist_antwoord: command not found", "Misschien bedoelde je: alles behalve dit"],
    ["rm: cannot remove 'schaamte': Device or resource busy", "Volgende vraag, nieuwe kansen!"],
    ["[ $antwoord = \"juist\" ]; echo $?", "1"],
]


def puntjes(n):
    return "{:,}".format(int(n)).replace(",", ".")


# --------------------------------------------------------------------------
#  Bouwstenen
# --------------------------------------------------------------------------
_stil = {}


def stille_achtergrond(d):
    """Vaste, goedkope achtergrond voor de kandidaten (weinig data via telnet)."""
    sl = (d.w, d.h)
    if sl not in _stil:
        if len(_stil) > 40:
            _stil.clear()
        rnd = __import__("random").Random(4)
        _stil[sl] = [[("·", rnd.choice((235, 236, 238)), ZWART) if rnd.random() < .07 else (" ", WIT, ZWART)
                      for _ in range(d.w)] for _ in range(d.h)]
    d.r = [r[:] for r in _stil[sl]]


def podium(d, t, lampen=True, vlokken=None):
    """Centreert het 80x24-podium en zet er bij plaats lampjes en Tuxen rond."""
    d.podium()
    if S.kerst:
        S.sneeuw(d, t, vlokken)
        S.sneeuwlandschap(d, t, d.ox - (20 if d.w >= 124 else 3))
    if lampen and d.w >= 84 and d.h >= 26:
        S.lampjes(d, t, -2, -1, 84, 26)
        if d.w >= 124:
            for x, f in ((-20 + 1, 0), (83, 1.4)):
                tux(d, x, 12, t + f, praat=True, spring=True)


def kop(d, spel, t, links, rechts, kleur=NEON):
    n = len(kleur)
    for x in range(80):
        d.zet(x, 0, " ", WIT, kleur[int((math.sin(x * .08 + t * 1.5) + 1) * .5 * (n // 2))])
    d.tekst(1, 0, links, WIT)
    d.tekst(79 - len(rechts), 0, rechts, WIT)


def tijdbalk(d, y, rest, totaal):
    f = max(0, min(1, rest / totaal))
    vol = f * 78
    ramp = VUUR if rest <= 5 else GOUD if f < .5 else ZUUR
    d.vul(0, y, 80, 1, " ", WIT, ZWART)
    for x in range(78):
        if x < int(vol):
            d.zet(x + 1, y, "█", ramp[int(x / 78 * (len(ramp) - 1))], ZWART)
        elif x == int(vol):
            d.zet(x + 1, y, "░▒▓█"[int((vol % 1) * 3.99)], ramp[int(x / 78 * (len(ramp) - 1))], ZWART)
        else:
            d.zet(x + 1, y, "░", 237, ZWART)


def vraagtekst(d, v, y=2):
    d.vul(0, y, 80, 2, " ", WIT, ZWART)
    regels = S.breek(v["vraag"], 76)
    for j, r in enumerate(regels[:2]):
        d.midden(y + j, r, 230)


def codevak(d, v, t, onthuld=False, y=4):
    regels = v["code"].split("\n")
    n = len(regels)
    d.schaduw(1, y, 54, n + 2)
    script = not regels[0].startswith("$ ") and not regels[0].startswith("Save")
    d.kader(1, y, 54, n + 2, 45, 233, titel="script.sh" if script else "terminal", stijl="enkel", titelfg=GEEL)
    for k, x in enumerate((47, 49, 51)):
        d.zet(x, y, "■", (203, 221, 83)[k], 233)
    for j, r in enumerate(regels):
        fout = onthuld and v["fout"] == j + 1
        bg = (124 if int(t * 3) % 2 else 88) if fout else 233
        if fout:
            d.vul(2, y + 1 + j, 52, 1, " ", WIT, bg)
        if script:
            d.tekst(2, y + 1 + j, "%2d" % (j + 1), WIT if fout else 241, bg)
        for i, (c, k) in enumerate(zip(r, kleurcode(r))):
            d.zet(5 + i, y + 1 + j, c, WIT if fout else k, bg)
        if fout:
            d.tekst(52, y + 1 + j, "◄", GEEL, bg)


def optieblok(d, x, y, i, tekst, staat="gewoon", t=0):
    """Antwoordknop van 38x3 in de Kahoot-kleuren."""
    letter, symbool, k, licht, donker = ANTWOORD[i]
    fg = WIT
    if staat == "dim":
        k, licht, donker, fg = 235, 238, 234, 243
    if staat == "gekozen" and int(t * 5) % 2:
        k, licht = licht, WIT
        fg = ZWART
    d.vul(x, y, 38, 3, " ", fg, k)
    d.tekst(x, y, "▀" * 38, licht, k)
    d.vul(x, y + 1, 6, 2, " ", WIT, donker)
    d.tekst(x, y, "▀" * 6, licht, donker)
    if S.kerst and staat != "dim":                   # sneeuw bovenop de knop
        for j in range(38):
            if math.sin(j * .55 + i * 2) + math.sin(j * .23 + i) > -.3:
                d.zet(x + j, y, "▀", WIT)
    d.tekst(x + 1, y + 1, letter + " " + symbool, WIT if staat != "dim" else 243, donker)
    for j in range(3):
        d.zet(x + 38, y + j, "█" if j else "▄", 234)
    regels = S.breek(tekst, 30)
    for j, r in enumerate(regels[:2]):
        d.tekst(x + 7, y + 1 + j, r, fg, k)


def opties(d, v, t, keuze=None, staat=None):
    for i, o in enumerate(v["opties"]):
        s = "gewoon" if keuze is None else "gekozen" if i == keuze else "dim"
        optieblok(d, 1 + (i % 2) * 40, 15 + (i // 2) * 4, i, o, s, t)


def toeters(d, spel):
    nu = time.monotonic()
    for t0, naam, kleur, rx, ry in spel.toets:
        a = nu - t0
        if a < 1.3:
            s = " ♪ TOET! %s ♪ " % naam
            # blijf weg van het IP-adres, de antwoorden en de uitleg
            x1, x2, y1, y2 = {"lobby": (0, 80, 3, 12), "onthul": (55, 80, 5, 13),
                              "ronde": (0, 80, 2, 12)}.get(spel.fase, (0, 80, 3, 20))
            x = int(x1 + rx * max(0, x2 - x1 - len(s) - 1))
            y = int(y1 + 2 + ry * (y2 - y1 - 2) - a * 2)
            d.tekst(x + (int(a * 20) % 2), y, s, ZWART if int(a * 10) % 2 else WIT,
                    kleur if int(a * 10) % 2 else 199)


def voet(d, s, fg=GRIJS, bg=ZWART):
    d.vul(0, 23, 80, 1, " ", fg, bg)
    d.midden(23, s[:80], fg, bg)


def rangkleur(r):
    return {1: 220, 2: 252, 3: 173}.get(r, GRIJS)


def ranglijst(d, spel, t, y=6, n=8, ik=None, anim=True):
    """Tussenstand waarin spelers van hun oude naar hun nieuwe plaats schuiven."""
    nu = spel.klassement()
    if not nu:
        return
    p = min(1, max(0, (spel.t() - .4) / 1.6)) if anim else 1
    p = p * p * (3 - 2 * p)
    top = max(1, nu[0].punten)
    for i, s in reversed(list(enumerate(nu))):
        van = min((s.vorige_plek or i + 1) - 1, n + 1)
        plek = van + (i - van) * p
        yy = y + plek * 2
        if i >= n and plek >= n - .5 or yy > y + n * 2 - 1:
            continue
        yy = int(round(yy))
        pt = s.vorige_punten + (s.punten - s.vorige_punten) * p
        zelf = s is ik
        bg = 236 if zelf else ZWART
        d.vul(1, yy, 78, 1, " ", WIT, bg)
        if zelf:
            d.tekst(1, yy, "►", GEEL if int(t * 4) % 2 else WIT, bg)
        d.tekst(3, yy, "%2d" % s.rang, rangkleur(s.rang), bg)
        d.tekst(7, yy, s.naam, s.kleur if s.online else DONKER, bg)
        b = pt / top * 40
        for x in range(40):
            if x < int(b):
                d.zet(21 + x, yy, "█" if x < b - 2 else "▓", s.kleur if x % 8 or zelf else s.kleur, bg)
            elif x == int(b) and pt:
                d.zet(21 + x, yy, "▒", s.kleur, bg)
            else:
                d.zet(21 + x, yy, "·", 237, bg)
        d.tekst(63, yy, "%7s" % puntjes(pt), WIT if pt >= 0 else ROOD if int(t * 4) % 2 else 203, bg)
        if s.vorige_punten and p >= 1:
            v = s.vorige_plek - (i + 1)
            if v:
                d.tekst(72, yy, ("▲%d" if v > 0 else "▼%d") % abs(v), GROEN if v > 0 else ROOD, bg)
        if s.reeks >= 3:
            d.tekst(76, yy, "x%d" % s.reeks, VUUR[6 + int(t * 8) % 5], bg)


# --------------------------------------------------------------------------
#  SCHERMEN VOOR DE BEAMER
# --------------------------------------------------------------------------
def beamer(d, spel, t, overlay=None):
    if d.w < 80 or d.h < 24:
        return te_klein(d, t)
    {"lobby": b_lobby, "ronde": b_ronde, "lees": b_vraag, "vraag": b_vraag, "onthul": b_onthul,
     "stand": b_stand, "podium": b_podium}[spel.fase](d, spel, t)
    if spel.fase in ("lobby", "ronde", "onthul", "stand", "podium"):
        toeters(d, spel)
    s, wanneer = spel.melding
    vers = s and time.monotonic() - wanneer < 3
    if vers and spel.fase == "lobby":
        d.vul(0, 22, 80, 1, " ", WIT, 124)
        d.midden(22, "♦ %s ♦" % s, WIT if int(t * 5) % 2 else GEEL, 124)
    elif vers and spel.fase != "vraag":
        d.schaduw(40 - len(s) // 2 - 3, 11, len(s) + 6, 3)
        d.kader(40 - len(s) // 2 - 3, 11, len(s) + 6, 3, GEEL, 124)
        d.midden(12, s, WIT, 124)
    if overlay:
        overlay(d, t)


def te_klein(d, t):
    d.vul(0, 0, d.w, d.h, " ", WIT, 88)
    for j, r in enumerate(["TE KLEIN!", "Maak je venster minstens 80 x 24.", "Nu: %d x %d" % (d.w, d.h)]):
        d.tekst(max(0, (d.w - len(r)) // 2), max(0, d.h // 2 - 1) + j, r, GEEL if j == 0 else WIT, 88)


def b_lobby(d, spel, t):
    S.plasma(d, t, "paars")
    podium(d, t)
    ramps = (VUUR, NEON, GOUD, IJS)
    ramp = ramps[int(t / 6) % 4]
    for i in range(2):                               # copper bars achter het logo
        y = 6 + math.sin(t * 1.3 + i * 2.2) * 6
        for j in range(-1, 2):
            if 0 <= int(y + j) < 13:
                d.vul(-d.ox, int(y + j), d.w, 1, "▀", (NEON, IJS)[i][4 - abs(j) * 2], (NEON, IJS)[i][3 - abs(j) * 2])
    mega(d, 7 + int(math.sin(t * 1.1) * 2), 1, "KERNEL", ramp, t, rand=True)
    mega(d, 5 + int(math.sin(t * 1.1 + 2) * 2), 7, "PANIEK!", ramp, t + .5, rand=True)
    # inloggen
    d.schaduw(2, 13, 76, 5)
    d.kader(2, 13, 76, 5, (GEEL, 196 if S.kerst else 201)[int(t * 2) % 2], ZWART, titel="DOE MEE! TYP IN JE TERMINAL", titelfg=WIT)
    cmd = "telnet %s" % spel.adres + ("" if spel.poort == 23 else " %d" % spel.poort)
    if S.breedte(cmd) <= 72:
        half_midden(d, 14, cmd, REGENBOOG, ZWART, t)
    else:
        adres = spel.adres
        if S.breedte(adres) <= 72:
            half_midden(d, 14, adres, [51, 87, 123, 159, 123, 87], ZWART, t)
        else:
            d.midden(15, adres, 87, ZWART)
        d.regenboog(40 - len(cmd) // 2, 17, " " + cmd + " ", t, bg=ZWART)
    # kandidaten
    sp = spel.online()
    d.vul(2, 18, 76, 3, " ", WIT, 233)
    s = " %d KANDIDA%s " % (len(sp), "AT" if len(sp) == 1 else "TEN")
    x, y = 3, 18
    d.tekst(x, y, s, ZWART, GEEL)
    x += len(s) + 1
    if not sp:
        d.tekst(x, y, "Wie durft er als eerste in te loggen" + "." * (int(t * 2) % 4), GRIJS, 233)
    rest = len(sp)
    for k in reversed(sp):                          # nieuwste eerst
        lang = len(k.naam) + 1
        if x + lang > (70 if y == 20 else 77):
            x, y = 3, y + 1
        if y > 20:
            break
        d.tekst(x, y, k.naam, k.kleur, 233)
        x += lang
        rest -= 1
    if rest:
        d.tekst(72, 20, "+%d" % rest, WIT, 233)
    # instellingen
    d.vul(0, 21, 80, 2, " ", WIT, ZWART)
    x = 3
    d.tekst(x, 21, "LABO:", GRIJS)
    for lab in (6, 7, 8, 9):
        x += 6 if lab == 6 else 5
        aan = lab in spel.labos
        d.tekst(x, 21, "[%d]" % lab, ZWART if aan else DONKER, GROEN if aan else ZWART)
    n = spel.aantal_vragen()
    d.tekst(32, 21, "[+/-] %d per labo = %d vragen, ±%d min" % (spel.per_ronde, n, round(n * (spel.standaard_tijd * .67 + 30) / 60)), GRIJS)
    if int(t * 2) % 2 or not sp:
        d.midden(22, "►►►  SPATIE = START DE SHOW  ◄◄◄", GEEL if sp else DONKER)
    d.tekst(1, 22, "M)uziek %s X)mas %s" % ("aan" if spel.geluid.aan else "uit", "aan" if S.kerst else "uit"), DONKER)
    if spel.geluid.say:
        s = "V)oice %s" % ("aan" if spel.geluid.stem else "uit")
        d.tekst(79 - len(s), 22, s, DONKER)
    S.scroller(d, 23, SCROLL, t, 80)


def b_ronde(d, spel, t):
    nr, tot, naam, sub, quote = spel.ronde_info()
    ft = spel.t()
    finale = spel.vraag["ronde"] == "F"
    S.plasma(d, t * 1.6, "rood" if finale else "blauw")
    if finale:
        S.vuurwerk(d, ft, 9)
    podium(d, t)
    kopje = "FINALE" if finale else "RONDE %d" % nr
    w = S.breedte(kopje, 2)
    schuif = int(max(0, 1 - ft * 1.8) ** 2 * 80)
    mega(d, (80 - w) // 2 - schuif, 2, kopje, VUUR if finale else GOUD, t, golf=.7, rand=True)
    half_midden(d, 9, naam, REGENBOOG if finale else IJS[6:], None, t, x=schuif)
    d.midden(13, " " + sub + " ", WIT, ZWART)
    tux(d, 8, 14, t, praat=ft < 5, spring=finale)
    ballon(d, 28, 15, 44, quote, typ=ft * 26)
    if ft > 1:
        d.midden(21, " %s " % ("2x PUNTEN VOOR ELKE VRAAG!" if finale else "ronde %d van %d" % (nr, tot)),
                 ZWART, GEEL if int(t * 3) % 2 else 208, x=28, w=44)


def _b_kop(d, spel, t):
    nr, tot, naam, *_ = spel.ronde_info()
    kop(d, spel, t, "KERNEL PANIEK!  Vraag %d/%d" % (spel.idx + 1, len(spel.vragen)),
        ("2x PUNTEN! " if spel.dubbel else "") + naam, VUUR[:7] if spel.dubbel else NEON)


def vraagscherm(d, spel, t, speler=None):
    """Het vraagscherm, gedeeld door beamer en kandidaten."""
    v = spel.vraag
    lees = spel.fase == "lees"
    rest = spel.rest()
    if lees:
        tijdbalk(d, 1, spel.t(), spel.leestijd())
    else:
        tijdbalk(d, 1, rest, spel.tijd + spel.bonus_tijd)
    vraagtekst(d, v)
    if v["code"]:
        codevak(d, v, t)
    else:
        tux(d, 6, 4, t, praat=lees)
        ballon(d, 25, 6, 30, GRAPPEN[spel.idx % len(GRAPPEN)], typ=spel.t() * 30 + (0 if lees else 200))
    if lees:
        if v["code"]:
            tux(d, 60, 4, t, praat=True)
        n = int(spel.t() * 2) % 4
        half_midden(d, 17, "LEES EERST" + "." * n + " " * 0, [GEEL, 220, 214, 220], None, t)
        d.midden(21, "De antwoorden verschijnen zo meteen", GRIJS)
        return
    sec = int(math.ceil(rest))
    paniek = sec <= 5
    ramp = VUUR if paniek else GOUD if sec <= 10 else ZUUR
    s = str(sec)
    schaal = 2 if S.breedte(s, 2) <= 23 else 1        # 100 seconden of meer: smallere cijfers
    w = S.breedte(s, schaal)
    trek = int(t * 12) % 2 if paniek else 0
    d.vul(56, 4, 24, 10, " ", WIT, ZWART)
    mega(d, 56 + (24 - w) // 2 + trek, 5, s, ramp, t, schaal, schaduw=52 if paniek else 22, glans=False)
    act = len(spel.online())
    st = sum(spel.stemmen())
    d.midden(11, "%d van %d gestemd" % (st, act), WIT, ZWART, x=56, w=24)
    b = int(20 * min(1, st / max(1, act)))
    d.tekst(58, 12, "█" * b + "░" * (20 - b), CYAAN, ZWART)
    opties(d, v, t, speler.antwoord if speler else None)


def b_vraag(d, spel, t):
    paniek = spel.fase == "vraag" and spel.rest() <= 5
    S.plasma(d, t * (3 if paniek else 1), "rood" if paniek else "blauw")
    podium(d, t * (2 if paniek else 1))
    _b_kop(d, spel, t)
    vraagscherm(d, spel, t)
    if spel.fase == "vraag":
        voet(d, "Stem via telnet: A, B, C of D  ·  J = joker  ·  presentator: + = 10 sec extra", DONKER)


def stemrijen(d, spel, y, p=1.0):
    v, st = spel.vraag, spel.stemmen()
    top = max(1, max(st))
    for i, o in enumerate(v["opties"]):
        letter, symbool, k, licht, donker = ANTWOORD[i]
        juist = i == v["juist"]
        d.vul(1, y + i, 78, 1, " ", WIT, 22 if juist else ZWART)
        d.tekst(1, y + i, " %s %s " % (letter, symbool), WIT, k)
        d.tekst(7, y + i, o[:46], WIT if juist else 243)
        if juist:
            d.tekst(7 + len(o) + 1, y + i, "√", GROEN)
        b = st[i] / top * 16 * p
        for x in range(16):
            if x < b:
                d.zet(57 + x, y + i, "█" if x < b - 1 else "▓", licht if juist else k)
        d.tekst(74, y + i, "%3d" % round(st[i] * p), WIT if juist else GRIJS)


def uitlegvak(d, v, y, w=76, typ=None):
    d.tekst(1, y, "─" * 78, 240, ZWART)
    d.tekst(3, y, " UITLEG ", ZWART, GEEL)
    over = 9999 if typ is None else int(typ)
    for j, r in enumerate(S.breek(v["uitleg"], w)):
        d.tekst(2, y + 1 + j, r[:max(0, over)], 230)
        over -= len(r)


def b_onthul(d, spel, t):
    v, ft = spel.vraag, spel.t()
    st = spel.stemmen()
    sp = max(1, sum(st), len(spel.online()))
    deel = st[v["juist"]] / sp
    goed = deel >= .4
    S.plasma(d, t, "groen" if goed else "paars")
    podium(d, t)
    d.vul(0, 1, 80, 23, " ", WIT, ZWART)
    if S.kerst:
        S.sneeuw(d, t)
    if goed and ft < 4:
        S.confetti(d, t, 50)
    _b_kop(d, spel, t)
    d.midden(1, "♦ HET JUISTE ANTWOORD ♦   %d%% had het juist" % round(deel * 100),
             GEEL if int(t * 3) % 2 else 208)
    vraagtekst(d, v)
    if v["code"]:
        codevak(d, v, t, onthuld=True)
    else:
        letter, symbool, k, licht, donker = ANTWOORD[v["juist"]]
        o = v["opties"][v["juist"]]
        d.schaduw(3, 6, 50, 5)
        d.kader(3, 6, 50, 5, licht, donker, stijl="blok")
        d.midden(8, o, WIT, donker, x=3, w=50)
    tux(d, 60, 4, t, praat=ft < 4, stemming="blij" if goed else "droef", spring=goed and ft < 5)
    stemrijen(d, spel, 14, min(1, ft / .8))
    uitlegvak(d, v, 18, typ=ft * 90)
    toon = [s for s in spel.klassement() if s.reeks >= 3]
    if spel.ontploft:
        n = spel.ontploft
        voet(d, "*** BOEM! %d JOKER%s ONTPLOFT! (-%d) ***" % (n, "" if n == 1 else "S", JOKER_STRAF),
             213 if int(t * 4) % 2 else ROOD)
    elif toon:
        s = max(toon, key=lambda s: s.reeks)
        voet(d, "♦♦♦ %s STAAT IN BRAND: %d op rij! ♦♦♦" % (s.naam, s.reeks), VUUR[6 + int(t * 8) % 6])


def b_stand(d, spel, t):
    S.plasma(d, t, "paars")
    podium(d, t)
    d.vul(0, 1, 80, 23, " ", WIT, ZWART)
    S.sneeuw(d, t) if S.kerst else S.sterren(d, t, 40)
    _b_kop(d, spel, t)
    half_midden(d, 2, "TUSSENSTAND", REGENBOOG, ZWART, t)
    ranglijst(d, spel, t)
    n = len(spel.vragen) - spel.idx - 1
    voet(d, "Nog %d vra%s te gaan!   ·   SPATIE in je telnet-venster = TOETEREN" % (n, "ag" if n == 1 else "gen")
         if n else "Dat was de laatste vraag... Wie wint er KERNEL PANIEK?", GEEL if not n else GRIJS)


TREDEN = ((2, 5, 6, 252, 244), (1, 29, 9, 220, 178), (3, 53, 4, 173, 130))


def b_podium(d, spel, t):
    ft = spel.t()
    wie = spel.klassement()
    S.plasma(d, t, "goud" if ft > 10 else "paars")
    podium(d, t)
    d.vul(0, 0, 80, 24, " ", WIT, ZWART)
    S.sneeuw(d, t) if S.kerst else S.sterren(d, t, 50, snel=.4)
    if ft > 10:
        S.vuurwerk(d, ft - 10, 2)
        S.confetti(d, t, 40)
    if ft <= 10:
        s = "EN DE WINNAAR IS..." if ft > 6.5 else "OP PLAATS 2..." if ft > 3.5 else "OP PLAATS 3..."
        s = s[:int(((ft - .5) % 3.5) * 14) + 1] if ft < 10 else s
        half_midden(d, 1, s or " ", GOUD[3:], None, t)
    elif wie:
        n = wie[0].naam.upper()
        half_midden(d, 1, n if S.breedte(n) < 78 else n[:10], REGENBOOG, None, t)
        d.midden(4, " WINT KERNEL PANIEK! ", ZWART, GEEL if int(t * 4) % 2 else WIT)
    for plaats, x, h, k, donker in TREDEN:
        wanneer = {3: 3, 2: 6, 1: 10}[plaats]
        bodem = 21
        g = min(1, max(0, (ft - wanneer + 1) * 1.2)) if ft < wanneer else 1
        hh = max(1, int(h * (g if ft > wanneer - 1 else .3)))
        for j in range(hh):
            y = bodem - j
            for i in range(22):
                teken = "█" if 2 <= i < 17 else "▓" if i < 2 or i < 19 else "▒"
                d.zet(x + i, y, teken, k if (j < hh - 1) else WIT, donker)
        if hh >= 4:
            half(d, x + 11 - S.breedte(str(plaats)) // 2, bodem - hh + 2, str(plaats), donker, k)
        if ft >= wanneer and len(wie) >= plaats:
            s = wie[plaats - 1]
            top = bodem - hh - 2
            d.midden(top, " %s " % s.naam, ZWART, s.kleur, x=x, w=22)
            d.midden(top + 1, puntjes(s.punten) + " punten", WIT, x=x, w=22)
            if plaats == 1:
                d.midden(top - 1, "♦ ▲ ♦ ▲ ♦", GEEL if int(t * 4) % 2 else 208, x=x, w=22)
        elif ft >= wanneer - 2.5 and int(t * 6) % 2:
            d.midden(bodem - hh - 1, "? ? ?", GEEL, x=x, w=22)
    pr = spel.prijzen()
    if ft > 13 and pr:
        titel, naam, uitleg = pr[int((ft - 13) / 5) % len(pr)]
        d.vul(0, 22, 80, 1, " ", WIT, 53)
        d.midden(22, "♦ %s: %s  (%s) ♦" % (titel, naam, uitleg), WIT, 53)
    voet(d, "N = nieuw spel met dezelfde kandidaten   ·   Q = stoppen" if ft > 13 else "", DONKER)


# --------------------------------------------------------------------------
#  SCHERMEN VOOR DE KANDIDATEN
# --------------------------------------------------------------------------
MODEM = [
    (0.0, "ATZ", WIT), (0.2, "OK", GROEN), (0.4, "ATDT 03-BASH-QUIZ", WIT),
    (0.8, "RING... RING...", GRIJS), (1.2, "piiiieeeep KRRRRRR bi-doing bi-doing KSSSSSSHHHHH", 208),
    (1.9, "CONNECT 57600/ARQ/V90/LAPM/V42BIS", GEEL), (2.2, "", WIT),
    (2.3, "Verbonden met KERNEL PANIEK! (lijn 1 van 1337)", CYAAN),
    (2.6, "Terminal: {term}  {w}x{h}  {modus}", CYAAN), (2.9, "ANSI-graphics gedetecteerd. Amai.", 213),
]
MODEM_DUUR = 3.5
K_VLOKKEN = 16                   # weinig sneeuw: elke vlok kost data via telnet


def k_modem(d, ct, info):
    d.vul(0, 0, d.w, d.h, " ", WIT, ZWART)
    for j, (wanneer, s, k) in enumerate(MODEM):
        if ct >= wanneer:
            s = s.format(**info)
            toon = s[:int((ct - wanneer) * 120) + 1]
            d.tekst(1, 1 + j, toon, k)
            if len(toon) < len(s) or j == len(MODEM) - 1:
                d.zet(1 + len(toon), 1 + j, "█", GROEN)


def k_login(d, spel, t, buf, fout, modus):
    stille_achtergrond(d)
    podium(d, t, vlokken=K_VLOKKEN)
    if S.kerst:
        S.kerstboom(d, 1, 14, t)
        S.kerstboom(d, 68, 14, t)
    mega(d, 7, 1, "KERNEL", VUUR, t)
    mega(d, 5, 7, "PANIEK!", VUUR, t + .4)
    d.regenboog(24, 13, "De Grote Bash-Foutenshow met Tux!", t)
    d.schaduw(14, 15, 52, 6)
    d.kader(14, 15, 52, 6, 45, 233, titel="KernelPaniek 2.0.36 (ttyp%d)" % (len(spel.spelers) % 100), titelfg=GEEL)
    d.tekst(17, 17, "quiz login: ", WIT, 233)
    d.tekst(29, 17, buf, GEEL, 233)
    if int(t * 2.5) % 2:
        d.zet(29 + len(buf), 17, "█", GROEN, 233)
    if fout:
        d.midden(19, fout, 210, 233)
    else:
        d.midden(19, "Kies je artiestennaam en druk op Enter", GRIJS, 233)
    d.midden(22, "Rare tekens op je scherm? Druk op TAB", GRIJS)
    d.midden(23, "nu: %s" % S.MODUSNAAM[modus], DONKER)


def _k_kop(d, spel, sp, t):
    kop(d, spel, 0, "%s" % sp.naam,
        ("x%d OP RIJ   " % sp.reeks if sp.reeks > 1 else "") +
        "%s ptn   plaats %s/%d" % (puntjes(sp.punten), sp.rang if sp.punten else "-", len(spel.spelers)))


def kandidaat(d, spel, sp, t, modus, bel):
    if d.w < 80 or d.h < 24:
        te_klein(d, t)
        if spel.fase == "vraag":
            s = "Stemmen kan toch: A B C D" if sp.antwoord is None else "Gestemd: " + "ABCD"[sp.antwoord]
            d.tekst(max(0, (d.w - len(s)) // 2), d.h - 1, s, GEEL, 88)
        return
    stille_achtergrond(d)
    podium(d, t, vlokken=K_VLOKKEN)
    {"lobby": k_lobby, "ronde": k_ronde, "lees": k_vraag, "vraag": k_vraag, "onthul": k_onthul,
     "stand": k_stand, "podium": k_podium}[spel.fase](d, spel, sp, t)
    if spel.fase in ("lobby", "stand"):
        s = "SPATIE = TOETER   ·   *: piepjes %s   ·   TAB: %s   ·   Ctrl+C: weg" % (
            "aan" if bel else "uit", S.MODUSNAAM[modus].split(" ")[0])
        voet(d, s, DONKER)
    if sp.client and time.monotonic() - sp.laatste_toet < .5 and spel.fase != "vraag":
        half_midden(d, 8, "TOET TOET!", [GEEL, 208, 201], ZWART, t, x=23, w=52)


def k_lobby(d, spel, sp, t):
    tux(d, 4, 2, t, praat=True)
    ballon(d, 23, 3, 52, "Welkom in de coulissen, %s! %s" % (sp.naam, GRAPPEN[int(t / 9) % len(GRAPPEN)]),
           typ=(t % 9) * 45)
    half_midden(d, 13, sp.naam.upper(), REGENBOOG, ZWART, t)
    d.midden(17, "Je zit erin! Kijk naar het grote scherm.", WIT)
    n = len(spel.online())
    d.midden(18, "%d kandida%s wachten op de start%s" % (n, "at" if n == 1 else "ten", "." * (int(t * 2) % 4)), GRIJS)
    d.midden(20, "Stemmen doe je met A, B, C of D. Snel zijn = meer punten!", CYAAN)
    d.midden(21, "J = JOKER, 1x per spel: juist = basispunten x2, fout of te laat = -%d" % JOKER_STRAF, 213)


def k_ronde(d, spel, sp, t):
    nr, tot, naam, sub, quote = spel.ronde_info()
    finale = spel.vraag["ronde"] == "F"
    s = "FINALE" if finale else "RONDE %d" % nr
    mega(d, (80 - S.breedte(s, 2)) // 2, 4, s, VUUR if finale else GOUD, t)
    half_midden(d, 12, naam, 213 if finale else CYAAN)
    if S.kerst:
        S.kerstboom(d, 1, 15, t)
        S.kerstboom(d, 68, 15, t)
    d.midden(16, sub, WIT)
    d.midden(20, "Vingers klaar boven A, B, C en D...", GEEL if int(t * 3) % 2 else 208)


def k_vraag(d, spel, sp, t):
    _k_kop(d, spel, sp, t)
    vraagscherm(d, spel, t, sp)
    if sp.joker_nu:
        s, k, b = "JOKER! Juist: x2, fout of te laat: -%d" % JOKER_STRAF, ZWART, 213
    elif sp.antwoord is not None:
        s, k, b = "", GRIJS, ZWART
    elif spel.dubbel:
        s, k, b = "Druk op A, B, C of D   ·   FINALE: alles x2, jokers tellen niet meer", GRIJS, ZWART
    elif sp.joker_over and spel.laatste_jokerkans():
        s, k, b = "LAATSTE KANS voor je JOKER! J: juist = x2, fout = -%d" % JOKER_STRAF, 213, ZWART
    elif sp.joker_over:
        s, k, b = "Druk op A, B, C of D   ·   J = JOKER: juist = x2, fout = -%d" % JOKER_STRAF, GRIJS, ZWART
    else:
        s, k, b = "Druk op A, B, C of D   ·   je joker is opgebruikt", GRIJS, ZWART
    if sp.antwoord is not None:
        s = (s + "   ·   " if s else "") + "%s verzonden in %.1f s" % ("ABCD"[sp.antwoord], sp.antwoord_t)
        if not sp.joker_nu:
            k = GROEN
    voet(d, s, k, b)


def k_onthul(d, spel, sp, t):
    v, ft = spel.vraag, spel.t()
    if sp.juist:
        S.confetti(d, t, 45)
        _k_kop(d, spel, sp, t)
        half_midden(d, 2, "JUIST!", ZUUR[4:], ZWART, t)
        d.midden(6, JUICH[(spel.idx + len(sp.naam)) % len(JUICH)], GEEL, ZWART)
        half_midden(d, 8, "+" + puntjes(sp.winst * min(1, ft / .8)), GEEL, ZWART)
        extra = []
        if sp.bonus:
            extra.append("reeks van %d: +%d" % (sp.reeks, sp.bonus))
        if sp.joker_nu:
            extra.append("JOKER: basispunten x2")
        if spel.dubbel:
            extra.append("FINALE x2")
        d.midden(12, "  ·  ".join(extra), 213, ZWART)
    else:
        _k_kop(d, spel, sp, t)
        te_laat = sp.antwoord is None
        half_midden(d, 2, "TE LAAT!" if te_laat else "FOUT!", VUUR[3:8], ZWART, t)
        if sp.joker_nu:
            d.midden(6, "JE JOKER IS ONTPLOFT! Hij lacht je uit.", 213, ZWART)
            half_midden(d, 8, puntjes(sp.winst * min(1, ft / .8)), ROOD if int(t * 4) % 2 else 203, ZWART)
            d.midden(12, "%s → %s punten" % (puntjes(sp.punten - sp.winst), puntjes(sp.punten)), WIT, ZWART)
        else:
            # het onvermijdelijke blauwe scherm, maar dan een kernel panic
            regels = PANIEK[(spel.idx + len(sp.naam)) % len(PANIEK)]
            d.vul(8, 6, 64, 6, " ", WIT, 19)
            d.tekst(10, 7, "[%7.2f]" % (1337 + spel.idx + .42), GRIJS, 19)
            for j, r in enumerate(regels):
                d.tekst(10 + (11 if j == 0 else 0), 7 + j, r[:60 - (11 if j == 0 else 0)], WIT, 19)
    letter, symbool, k, licht, donker = ANTWOORD[v["juist"]]
    d.vul(1, 14, 78, 2, " ", WIT, k)
    d.tekst(1, 14, "▀" * 78, licht, k)
    d.tekst(3, 15, "%s %s  %s" % (letter, symbool, v["opties"][v["juist"]]), WIT, k)
    d.tekst(64, 15, "juist antwoord", WIT, k)
    d.vul(0, 17, 80, 6, " ", WIT, ZWART)
    uitlegvak(d, v, 17)
    voet(d, "SPATIE = TOETER" + ("  ·  druk maar, je hebt het verdiend!" if sp.juist else ""), DONKER)
    if not sp.juist and ft < .7:
        S.ruis(d, t, .18 * (1 - ft / .7))


def k_stand(d, spel, sp, t):
    _k_kop(d, spel, sp, t)
    half_midden(d, 2, "TUSSENSTAND", NEON[5:], ZWART)
    ranglijst(d, spel, t, ik=sp)
    kl = spel.klassement()
    if sp.punten < 0:
        s = "Onder nul! Eén juist antwoord en je staat weer boven water."
    elif kl[0].punten <= 0:
        s = "Nog niemand heeft punten. Alles kan nog!"
    elif sp.rang > 1 and len(kl) >= sp.rang:
        voor = kl[sp.rang - 2]
        s = "Plaats %d, %s punten achter %s" % (sp.rang, puntjes(voor.punten - sp.punten), voor.naam)
    else:
        s = "JIJ STAAT OP KOP! Niet achterom kijken..."
    d.midden(22, s, GEEL, ZWART)


def k_podium(d, spel, sp, t):
    ft = spel.t()
    if ft < 10:
        half_midden(d, 5, "TROMGEROFFEL", [GEEL, 214, 208, 214], ZWART, t)
        d.midden(10, "Kijk naar het grote scherm" + "." * (int(t * 2) % 4), WIT)
        tux(d, 32, 12, t, praat=True, spring=True)
        return
    top = sp.rang <= 3 and sp.punten > 0
    if top:
        S.vuurwerk(d, ft - 10, 5)
    s = {1: "GEWONNEN!", 2: "ZILVER!", 3: "BRONS!"}.get(sp.rang if top else 0, "PLAATS %d" % sp.rang)
    half_midden(d, 2, s, REGENBOOG if sp.rang == 1 else rangkleur(sp.rang) if top else CYAAN, ZWART, t)
    half_midden(d, 7, sp.naam.upper(), sp.kleur, ZWART)
    d.midden(12, "%s punten  ·  %d juist  ·  %d fout" % (puntjes(sp.punten), sp.goed, sp.fout), WIT, ZWART)
    d.midden(13, "langste reeks %d  ·  %d keer getoeterd" % (sp.beste_reeks, sp.toeters), GRIJS, ZWART)
    y = 15
    for titel, naam, uitleg in spel.prijzen():
        if naam == sp.naam:
            d.midden(y, " ♦ %s ♦ %s " % (titel, uitleg), ZWART, 213)
            y += 1
    if sp.fout == 0 and sp.goed:
        d.midden(19, "FOUTLOOS! Jij mag voortaan zonder sudo.", GROEN, ZWART)
    elif sp.goed == 0:
        d.midden(19, ("Onder nul! " if sp.punten < 0 else "Nul op de teller. ") + "Maar man, wat een uithouding!", 208, ZWART)
    else:
        d.midden(19, "Lees de fouten nog eens na, dan is je examen een echo!", CYAAN, ZWART)
    voet(d, "SPATIE = TOETER   ·   Ctrl+C = ophangen (NO CARRIER)", DONKER)
