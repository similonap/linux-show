#!/usr/bin/env python3
"""
KERNEL PANIEK! - De Grote Bash-Foutenshow

    python3 quiz.py                 start de show (dit venster = het grote scherm)
    telnet <ip-adres> 2323          zo doen de studenten mee

Enkel de standaardbibliotheek van Python 3.8+ is nodig. Zie README.md voor alle opties.
"""

import argparse
import asyncio
import os
import secrets
import shutil
import signal
import socket
import sys
import time
import traceback

import beelden
import scherm as S
from geluid import Geluid
from spel import Spel
from vragen import RONDES, VRAGEN

HIER = os.path.dirname(os.path.abspath(__file__))
FPS = 15
MAX_CLIENTS = 250
MAX_PER_IP = 60                  # ruim: een hele klas kan achter één NAT-adres zitten
NAAM_MAX = 12
NAAM_TEKENS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-.! éèëêàâäïîöôüûçñÇ")

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
ECHO, SGA, TTYPE, NAWS = 1, 3, 24, 31


def log(*a):
    try:
        with open(os.path.join(HIER, "quiz.log"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\n")
    except OSError:
        pass


# --------------------------------------------------------------------------
#  TOETSEN: bytes -> namen ('a', 'enter', 'op', ...)
# --------------------------------------------------------------------------
PIJL = {"A": "op", "B": "neer", "C": "rechts", "D": "links"}
CTRL = {"\r": "enter", "\n": "enter", "\t": "tab", "\x7f": "wis", "\b": "wis",
        "\x03": "ctrl-c", "\x04": "ctrl-d", "\x15": "wisalles"}


def toetsen(data):
    s = data.decode("utf-8", "ignore")
    uit, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\x1b":
            if i + 2 < len(s) and s[i + 1] in "[O":
                j = i + 2
                while j < len(s) and not "@" <= s[j] <= "~":
                    j += 1
                if j < len(s) and s[j] in PIJL:
                    uit.append(PIJL[s[j]])
                i = j + 1
                continue
            uit.append("esc")
        elif c == "\r" and i + 1 < len(s) and s[i + 1] in "\n\0":
            uit.append("enter")
            i += 1
        elif c in CTRL:
            uit.append(CTRL[c])
        elif c >= " ":
            uit.append(c)
        i += 1
    return uit


class Overgang:
    """Onthoudt het vorige scherm en mengt het met het nieuwe bij een scènewissel."""

    def __init__(self):
        self.scene = self.rijen = self.oud = None
        self.begin = 0.0
        self.nr = 0

    def pas_toe(self, doek, scene, nu, duur=.6):
        if scene != self.scene:
            if self.scene is not None:
                self.oud, self.begin = self.rijen, nu
                self.nr += 1
            self.scene = scene
        if self.oud:
            p = (nu - self.begin) / duur
            if p >= 1:
                self.oud = None
            else:
                S.overgang(self.oud, doek, p * 1.1, S.OVERGANGEN[self.nr % len(S.OVERGANGEN)])
        self.rijen = doek.r


# --------------------------------------------------------------------------
#  DE BEDIENING VAN DE PRESENTATOR
# --------------------------------------------------------------------------
class Bediening:
    """Vertaalt toetsen van de presentator naar acties. Ook bruikbaar via telnet."""

    def __init__(self, app):
        self.app = app
        self.venster = None              # None, 'stop' of 'schop'
        self.keuze = 0

    def toets(self, k):
        spel = self.app.spel
        k = k.lower()
        if self.venster == "stop":
            if k in ("j", "y", "ctrl-c"):
                self.app.stop.set()
            else:
                self.venster = None
            return
        if self.venster == "schop":
            lijst = list(spel.spelers.values())
            if k in ("op", "neer") and lijst:
                self.keuze = (self.keuze + (1 if k == "neer" else -1)) % len(lijst)
            elif k == "enter" and lijst:
                s = lijst[min(self.keuze, len(lijst) - 1)]
                spel.verwijder(s)
                spel.meld("%s is buitengezwierd" % s.naam)
                self.venster = None
            elif k in ("esc", "k", "q", "ctrl-c"):
                self.venster = None
            return
        if k in (" ", "enter", "rechts"):
            spel.volgende()
        elif k in ("q", "ctrl-c"):
            self.venster = "stop"
        elif k == "k" and spel.spelers:
            self.venster, self.keuze = "schop", 0
        elif k == "m":
            spel.geluid.schakel()
            spel.meld("Geluid %s" % ("aan" if spel.geluid.aan else "uit"))
        elif k == "v" and spel.geluid.say:
            spel.geluid.stem = not spel.geluid.stem
            spel.meld("Stem van %s %s" % (spel.geluid.say, "aan" if spel.geluid.stem else "uit"))
            spel.geluid.zeg("Hallo! Ik ben uw presentator!")
        elif k == "x":
            S.zet_kerst(not S.kerst)
            spel.meld("Kerstmodus %s" % ("aan" if S.kerst else "uit"))
        elif k == "t":
            spel.toeter_aan = not spel.toeter_aan
            spel.meld("Toeters %s" % ("toegestaan" if spel.toeter_aan else "in beslag genomen"))
        elif k == "n" and spel.fase == "podium" and spel.t() > 10:
            spel.opnieuw()
        elif spel.fase == "vraag" and k in "+=":
            spel.bonus_tijd += 10
            spel.geluid.speel("erbij")
        elif spel.fase == "lobby":
            if k in "6789":
                spel.labos ^= {int(k)}
            elif k in "+=":
                spel.per_ronde = min(20, spel.per_ronde + 1)
            elif k == "-":
                spel.per_ronde = max(1, spel.per_ronde - 1)

    def overlay(self):
        return {"stop": self._stop, "schop": self._schop, None: None}[self.venster]

    def _stop(self, d, t):
        d.schaduw(20, 9, 40, 5)
        d.kader(20, 9, 40, 5, S.GEEL, 88, titel="Ctrl+C")
        d.midden(11, "Show stoppen? J)a / N)ee", S.WIT, 88)

    def _schop(self, d, t):
        lijst = list(self.app.spel.spelers.values())
        if not lijst:
            self.venster = None
            return
        self.keuze = min(self.keuze, len(lijst) - 1)
        d.schaduw(22, 4, 36, 16)
        d.kader(22, 4, 36, 16, S.GEEL, 88, titel="kill -9 ...")
        van = max(0, min(self.keuze - 5, len(lijst) - 12))
        for j, s in enumerate(lijst[van:van + 12]):
            zelf = van + j == self.keuze
            d.tekst(24, 5 + j, ("► " if zelf else "  ") + s.naam.ljust(14) + ("" if s.online else "offline"),
                    S.ZWART if zelf else S.WIT, S.GEEL if zelf else 88)
        d.midden(18, "pijltjes, Enter = weg, Esc", S.WIT, 88)


# --------------------------------------------------------------------------
#  EEN TELNET-VERBINDING
# --------------------------------------------------------------------------
class Client:
    def __init__(self, app, reader, writer):
        self.app, self.reader, self.writer = app, reader, writer
        self.ip = (writer.get_extra_info("peername") or ("?",))[0]
        self.w, self.h = 80, 24
        self.term = "onbekend"
        self.modus_gekozen = False
        self.beeld = S.Beeld(S.RIJK)
        self.begonnen = False
        self.staat = "modem"             # modem -> login -> spel, of code -> beamer
        self.t0 = time.monotonic()
        self.buf, self.fout = "", ""
        self.speler = None
        self.piep = True
        self.dringend = True
        self.weg = False
        self.overgang = Overgang()
        self.bediening = None
        self._rest = b""

    # ----------------------------------------------------------- uitvoer
    def stuur(self, data):
        if data and not self.weg and not self.writer.is_closing():
            self.writer.write(data)

    def bel(self, n=1):
        if self.piep:
            self.stuur(b"\x07" * n)

    def einde(self, *regels):
        """Nette afsluiter: herstel de terminal en hang op."""
        if self.weg:
            return
        tekst = "".join("\x1b[%d;1H%s" % (j + 1, r) for j, r in enumerate(regels + ("", "NO CARRIER", "")))
        self.stuur(self.beeld.stop() + tekst.encode("ascii", "replace") + b"\r\n")
        self.weg = True
        self.writer.close()

    def schop(self):
        if self.speler:
            self.speler.client = None
            self.speler = None
        self.einde("De presentator heeft je proces beeindigd (kill -9).")

    # ----------------------------------------------------------- telnetprotocol
    def ontleed(self, data):
        """Haalt telnet-commando's uit de stroom en geeft de echte toetsen terug."""
        data = self._rest + data
        self._rest = b""
        uit, i, n = bytearray(), 0, len(data)
        while i < n:
            b = data[i]
            if b != IAC:
                uit.append(b)
                i += 1
                continue
            if i + 1 >= n:
                break
            cmd = data[i + 1]
            if cmd == IAC:
                i += 2
            elif cmd in (DO, DONT, WILL, WONT):
                if i + 2 >= n:
                    break
                if cmd == WILL and data[i + 2] == TTYPE:
                    self.stuur(bytes([IAC, SB, TTYPE, 1, IAC, SE]))
                i += 3
            elif cmd == SB:
                einde = data.find(bytes([IAC, SE]), i + 2)
                if einde < 0:
                    if n - i > 512:          # onzin, negeren
                        i = n
                    break
                self.subonderhandeling(data[i + 2:einde].replace(b"\xff\xff", b"\xff"))
                i = einde + 2
            else:
                i += 2
        self._rest = data[i:][:600]
        return bytes(uit)

    def subonderhandeling(self, sb):
        if len(sb) >= 5 and sb[0] == NAWS:
            w, h = sb[1] * 256 + sb[2], sb[3] * 256 + sb[4]
            if w and h:
                self.w, self.h = max(10, min(160, w)), max(4, min(50, h))
                self.dringend = True
        elif len(sb) > 2 and sb[0] == TTYPE:
            self.term = "".join(chr(c) for c in sb[2:22] if 32 < c < 127).lower() or "onbekend"
            if not self.modus_gekozen:
                if self.term in ("ansi", "vtnt", "vt100", "vt52", "pcansi"):
                    self.zet_modus(S.DOS)       # telnet.exe van Windows
                elif self.term == "linux":
                    self.zet_modus(S.SIMPEL)    # tekstconsole

    def zet_modus(self, modus):
        self.stuur(self.beeld.stop())
        self.beeld = S.Beeld(modus)
        self.begonnen = False

    # ----------------------------------------------------------- invoer
    def toets(self, k):
        self.dringend = True
        spel = self.app.spel
        if k == "ctrl-d" or (k == "ctrl-c" and self.staat != "beamer"):
            self.einde("Bedankt om te spelen! Tot de volgende kernel panic.")
            return
        if k == "tab":
            self.modus_gekozen = True
            self.zet_modus(S.MODI[(S.MODI.index(self.beeld.modus) + 1) % 3])
            return
        if self.staat == "modem":
            self.staat = "login"
        elif self.staat == "login":
            self.toets_login(k)
        elif self.staat == "beamer":
            self.bediening.toets(k)
        elif self.staat == "spel" and self.speler:
            k = k.lower()
            if k == "*":
                self.piep = not self.piep
            elif k == " ":
                spel.toeter(self.speler)
            elif k == "j":
                spel.joker(self.speler)
            elif len(k) == 1 and k in "abcd":
                spel.stem(self.speler, "abcd".index(k))
            elif len(k) == 1 and k in "1234":
                spel.stem(self.speler, "1234".index(k))

    def toets_login(self, k):
        if k == "wis":
            self.buf = self.buf[:-1]
        elif k == "wisalles":
            self.buf = ""
        elif k == "enter":
            self.login(" ".join(self.buf.split()))
        elif len(k) == 1 and len(self.buf) < NAAM_MAX and k in NAAM_TEKENS:
            self.buf += k
            self.fout = ""

    def login(self, naam):
        spel = self.app.spel
        self.buf = ""
        if self.app.code and secrets.compare_digest(naam.encode(), self.app.code.encode()):
            self.staat, self.bediening = "beamer", self.app.bediening
            return
        naam = naam.lstrip("-. ")
        if len(naam) < 2 or not any(c.isalnum() for c in naam):
            self.fout = "Minstens 2 letters graag!"
            return
        if naam.lower() in ("root", "admin", "presentator", "tux"):
            self.fout = "%s: Permission denied. Mooi geprobeerd!" % naam
            return
        s = spel.spelers.get(naam.lower())
        if s and s.online:
            self.fout = "%s is al ingelogd. Kies iets anders." % s.naam
            return
        if s:                                    # verbinding kwijt geweest: score blijft
            spel.meld("%s is terug van weggeweest!" % s.naam)
            spel.geluid.speel("erbij")
        else:
            s = spel.voeg_toe(naam)
        s.client, self.speler = self, s
        self.staat = "spel"
        log("login", s.naam, self.ip, self.term, "%dx%d" % (self.w, self.h), self.beeld.modus)

    # ----------------------------------------------------------- tekenen
    def teken(self, nu):
        if self.weg or self.writer.is_closing():
            return
        if self.writer.transport.get_write_buffer_size() > 48000:
            return                               # trage lijn: beeldje overslaan
        self.dringend = False
        if not self.begonnen:
            self.begonnen = True
            self.stuur(self.beeld.start())
        d = S.Doek(self.w, self.h)
        ct = nu - self.t0
        scene = self.staat
        if self.staat == "modem":
            beelden.k_modem(d, ct, dict(term=self.term, w=self.w, h=self.h, modus=S.MODUSNAAM[self.beeld.modus]))
            if ct > beelden.MODEM_DUUR:
                self.staat = "login"
        elif self.staat == "login":
            beelden.k_login(d, self.app.spel, nu, self.buf, self.fout, self.beeld.modus)
        elif self.staat == "beamer":
            beelden.beamer(d, self.app.spel, nu, self.app.bediening.overlay())
            scene = self.app.scene()
        else:
            beelden.kandidaat(d, self.app.spel, self.speler, nu, self.beeld.modus, self.piep)
            scene = self.app.scene()
        self.overgang.pas_toe(d, scene, nu)
        self.stuur(self.beeld.frame(d))

    # ----------------------------------------------------------- levensloop
    async def leef(self):
        self.stuur(bytes([IAC, WILL, ECHO, IAC, WILL, SGA, IAC, DO, SGA, IAC, DO, NAWS, IAC, DO, TTYPE]))
        try:
            while not self.weg:
                # wie niet inlogt, vliegt er na 5 minuten uit
                data = await asyncio.wait_for(self.reader.read(512), None if self.staat in ("spel", "beamer") else 300)
                if not data:
                    break
                for k in toetsen(self.ontleed(data)):
                    if self.weg:
                        break
                    self.toets(k)
        except (ConnectionError, asyncio.TimeoutError, OSError):
            pass
        finally:
            if self.speler and self.speler.client is self:
                self.speler.client = None
                if self.app.spel.fase == "lobby":
                    self.app.spel.verwijder(self.speler)
            self.weg = True
            self.writer.close()


# --------------------------------------------------------------------------
#  HET GROTE SCHERM (deze terminal)
# --------------------------------------------------------------------------
class GrootScherm:
    def __init__(self, app, modus):
        import termios
        import tty
        self.app = app
        self.termios = termios
        self.fd = sys.stdin.fileno()
        self.uit = sys.stdout.fileno()
        self.oud = termios.tcgetattr(self.fd)
        tty.setraw(self.fd)
        self.beeld = S.Beeld(modus)
        self.overgang = Overgang()
        self.bezig = False
        self.schrijf(self.beeld.start())
        asyncio.get_running_loop().add_reader(self.fd, self.lees)

    def schrijf(self, data):
        while data:
            try:
                data = data[os.write(self.uit, data):]
            except BlockingIOError:
                time.sleep(.005)

    def lees(self):
        try:
            data = os.read(self.fd, 512)
        except OSError:
            data = b""
        if not data:
            self.app.stop.set()
            return
        for k in toetsen(data):
            self.app.bediening.toets(k)

    async def teken(self, nu):
        if self.bezig:                           # terminal kan niet volgen: overslaan
            return
        w, h = shutil.get_terminal_size()
        d = S.Doek(max(10, min(w, 240)), max(4, min(h, 70)))
        beelden.beamer(d, self.app.spel, nu, self.app.bediening.overlay())
        self.overgang.pas_toe(d, self.app.scene(), nu)
        data = self.beeld.frame(d)
        if data:
            self.bezig = True

            def klaar(_):
                self.bezig = False
            # in een aparte thread, zodat een trage terminal de kandidaten niet ophoudt
            asyncio.get_running_loop().run_in_executor(
                None, self.schrijf, b"\x1b[?2026h" + data + b"\x1b[?2026l").add_done_callback(klaar)

    def herstel(self):
        try:
            asyncio.get_running_loop().remove_reader(self.fd)
        except (RuntimeError, ValueError):
            pass
        self.schrijf(self.beeld.stop())
        self.termios.tcsetattr(self.fd, self.termios.TCSADRAIN, self.oud)


# --------------------------------------------------------------------------
#  DE APPLICATIE
# --------------------------------------------------------------------------
class App:
    def __init__(self, args):
        self.args = args
        self.stop = asyncio.Event()
        self.clients = set()
        self.code = args.code
        self.spel = Spel(Geluid(not args.stil), args.adres or mijn_ip(), args.poort, args.per_labo,
                         args.auto, args.bots, None if args.geen_resultaten else os.path.join(HIER, "resultaten"), args.tijd)
        self.bediening = Bediening(self)

    def scene(self):
        s = self.spel
        # lees -> vraag is geen nieuwe scène: de antwoorden verschijnen gewoon
        return ("vraag" if s.fase == "lees" else s.fase, s.idx)

    async def nieuwe_client(self, reader, writer):
        ip = (writer.get_extra_info("peername") or ("?",))[0]
        if len(self.clients) >= MAX_CLIENTS or sum(c.ip == ip for c in self.clients) >= MAX_PER_IP:
            writer.write(b"BUSY - alle lijnen zijn bezet. Probeer later opnieuw.\r\n")
            writer.close()
            return
        c = Client(self, reader, writer)
        self.clients.add(c)
        nu = time.monotonic()
        if self.spel.fase == "lobby" and nu - self.spel.laatste_modem > 6:
            self.spel.laatste_modem = nu
            self.spel.geluid.speel("modem", .25)
        try:
            await c.leef()
        except Exception:
            log("client:", traceback.format_exc())
        finally:
            self.clients.discard(c)

    async def teken_lus(self, groot):
        tel, kost = 0, .002
        while not self.stop.is_set():
            begin = time.monotonic()
            try:
                self.spel.tik()
                if groot:
                    await groot.teken(begin)
            except Exception:
                log("show:", traceback.format_exc())
            # Kandidaten krijgen minder beelden per seconde naarmate er meer zijn.
            deel = max(2, int(len(self.clients) * kost * FPS / .4) + 1)
            for i, c in enumerate(list(self.clients)):
                if c.dringend or (tel + i) % (1 if c.staat == "beamer" else deel) == 0:
                    a = time.monotonic()
                    try:
                        c.teken(a)
                    except Exception:
                        log("teken:", traceback.format_exc())
                    kost = kost * .97 + (time.monotonic() - a) * .03
            tel += 1
            await asyncio.sleep(max(.004, 1 / FPS - (time.monotonic() - begin)))

    async def draai(self):
        a = self.args
        try:
            server = await asyncio.start_server(self.nieuwe_client, a.luister, a.poort, limit=4096)
        except OSError as e:
            sys.exit("Kan poort %d niet openen: %s\n%s" % (a.poort, e.strerror or e,
                     "Poorten onder 1024 vragen sudo." if a.poort < 1024 else "Probeer een andere poort: --poort 2424"))
        loop = asyncio.get_running_loop()
        for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            loop.add_signal_handler(s, self.stop.set)
        groot = None
        if not a.zonder_scherm:
            groot = GrootScherm(self, a.modus)
        else:
            if not self.code:
                self.code = "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(8))
            print("KERNEL PANIEK! luistert op poort %d\n  kandidaten : telnet %s %d\n"
                  "  presentator: zelfde commando, log in met: %s" % (a.poort, self.spel.adres, a.poort, self.code),
                  flush=True)
        try:
            lus = asyncio.ensure_future(self.teken_lus(groot))
            await self.stop.wait()
            await lus
        finally:
            for c in list(self.clients):
                c.einde("De show is afgelopen. Bedankt en tot de volgende!")
            server.close()
            await asyncio.sleep(.2)
            if groot:
                groot.herstel()
            self.spel.geluid.stop()


def mijn_ip():
    """Het lokale IP-adres van de standaardroute (er wordt niets verstuurd)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def controleer():
    """Test of elke vraag op een 80x24-scherm past."""
    fouten = []
    for v in VRAGEN:
        regels = v["code"].split("\n")
        p = []
        if len(regels) > 8:
            p.append("code heeft %d regels (max 8)" % len(regels))
        p += ["coderegel te lang (%d): %s" % (len(r), r) for r in regels if len(r) > 47]
        p += ["antwoord te lang (%d): %s" % (len(o), o) for o in v["opties"]
              if len(o) > 46 or len(S.breek(o, 30)) > 2]
        if len(S.breek(v["vraag"], 76)) > 2:
            p.append("vraag te lang")
        if len(S.breek(v["uitleg"], 76)) > 4:
            p.append("uitleg te lang (%d regels)" % len(S.breek(v["uitleg"], 76)))
        if not 2 <= len(v["opties"]) <= 4 or len(set(v["opties"])) != len(v["opties"]):
            p.append("geef 2 tot 4 verschillende antwoorden")
        if v["labo"] not in RONDES:
            p.append("onbekend labo %s" % v["labo"])
        if v["fout"] > len(regels):
            p.append("fout= wijst naar een regel die niet bestaat")
        fouten += ["[labo %s] %s\n    %s" % (v["labo"], v["vraag"], x) for x in p]
    for lab in (6, 7, 8, 9):
        print("labo %d: %2d vragen + %d voor de finale" % (
            lab, sum(v["labo"] == lab and not v["finale"] for v in VRAGEN),
            sum(v["labo"] == lab and v["finale"] for v in VRAGEN)))
    print("\n".join(fouten) or "Alle %d vragen passen op het scherm." % len(VRAGEN))
    return 1 if fouten else 0


def main():
    p = argparse.ArgumentParser(description="KERNEL PANIEK! - de Grote Bash-Foutenshow via telnet",
                                add_help=False)
    p.add_argument("-h", "--help", action="help", help="toon deze hulp")
    p.add_argument("--poort", type=int, default=2323, help="telnet-poort (standaard 2323)")
    p.add_argument("--adres", help="IP-adres of naam die op het scherm komt (standaard: automatisch)")
    p.add_argument("--luister", default=None, help="luister enkel op dit adres (standaard: overal)")
    p.add_argument("--per-labo", type=int, default=4, metavar="N", help="aantal vragen per labo (standaard 4)")
    p.add_argument("--tijd", type=int, default=90, metavar="SEC", help="bedenktijd per vraag (standaard 90 seconden)")
    p.add_argument("--bots", type=int, default=0, metavar="N", help="voeg N nepkandidaten toe (om te testen)")
    p.add_argument("--auto", action="store_true", help="de show loopt vanzelf door, zonder presentator")
    p.add_argument("--demo", action="store_true", help="kort voor: --bots 14 --auto")
    p.add_argument("--stil", action="store_true", help="geen geluid")
    p.add_argument("--simpel", dest="modus", action="store_const", const=S.SIMPEL, default=S.RIJK,
                   help="gebruik 16 kleuren op het grote scherm")
    p.add_argument("--kerst", action="store_true", help="kerstthema: sneeuw, lichtjes en Tux met een muts")
    p.add_argument("--zonder-scherm", action="store_true",
                   help="enkel server; de presentator logt ook in via telnet, met een code")
    p.add_argument("--code", help="geheime loginnaam (max %d tekens) voor de presentator via telnet" % NAAM_MAX)
    p.add_argument("--geen-resultaten", action="store_true", help="bewaar geen csv-bestanden")
    p.add_argument("--check", action="store_true", help="controleer de vragenbank en stop")
    a = p.parse_args()
    if a.check:
        sys.exit(controleer())
    if a.demo:
        a.auto, a.bots = True, a.bots or 14
    a.per_labo = max(1, a.per_labo)
    S.zet_kerst(a.kerst)
    if not 5 <= a.tijd <= 600:
        p.error("--tijd moet tussen 5 en 600 seconden liggen")
    if a.code and (not 4 <= len(a.code) <= NAAM_MAX or not set(a.code) <= NAAM_TEKENS or " " in a.code):
        p.error("--code moet 4 tot %d gewone letters of cijfers zijn" % NAAM_MAX)
    if not a.zonder_scherm and not (sys.stdin.isatty() and sys.stdout.isatty()):
        p.error("geen terminal gevonden. Gebruik --zonder-scherm om enkel de server te starten.")

    async def start():
        await App(a).draai()
    asyncio.run(start())
    print("Bedankt voor het kijken naar KERNEL PANIEK! Tot de volgende keer.")


if __name__ == "__main__":
    main()
