"""
geluid.py - chiptune-synthesizer in pure Python.

Alle muziek en effecten worden bij de start zelf berekend (blokgolven en ruis, zoals
op een geluidskaart uit 1992) en afgespeeld met afplay, paplay, aplay of ffplay.
"""

import array
import atexit
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import wave

HZ = 22050
NOOT = {n: i for i, n in enumerate(
    ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def freq(naam):
    return 440 * 2 ** ((NOOT[naam[:-1]] + (int(naam[-1]) - 4) * 12 - 9) / 12)


class Spoor:
    def __init__(self, sec):
        self.b = [0.0] * int(sec * HZ)

    def toon(self, t, f, duur, vol=.2, duty=.5, glij=0.0, uitsterf=1.0, vibrato=0.0):
        """Blokgolf. glij = frequentieverandering in Hz per seconde."""
        a, n, b = int(t * HZ), int(duur * HZ), self.b
        fase = 0.0
        for i in range(min(n, len(b) - a)):
            v = f + glij * i / HZ
            if vibrato and (i // 900) % 2:
                v *= 1 + vibrato
            fase = (fase + max(20, v) / HZ) % 1
            env = min(1, i / 60) * (1 - uitsterf * i / n) * min(1, (n - i) / 60)
            b[a + i] += (vol if fase < duty else -vol) * env

    def driehoek(self, t, f, duur, vol=.3):
        a, n, b = int(t * HZ), int(duur * HZ), self.b
        stap = f / HZ
        for i in range(min(n, len(b) - a)):
            p = (i * stap) % 1
            b[a + i] += (4 * abs(p - .5) - 1) * vol * min(1, (n - i) / 200, i / 40)

    def ruis(self, t, duur, vol=.2, grof=1):
        a, n, b = int(t * HZ), int(duur * HZ), self.b
        v = 0
        for i in range(min(n, len(b) - a)):
            if i % grof == 0:
                v = random.uniform(-vol, vol)
            b[a + i] += v * (1 - i / n) ** 2

    def kick(self, t, vol=.5):
        self.toon(t, 150, .12, vol, glij=-1000)

    def bewaar(self, pad):
        data = array.array("h", (int(max(-1, min(1, v)) * 30000) for v in self.b))
        if sys.byteorder == "big":
            data.byteswap()
        with wave.open(pad, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(HZ)
            w.writeframes(data.tobytes())


def _lobby():
    """Vrolijke spelprogramma-deun, 16 maten, naadloos te herhalen."""
    s16 = 60 / 138 / 4
    s = Spoor(s16 * 16 * 8)
    akkoorden = [("C", "E", "G"), ("A", "C", "E"), ("F", "A", "C"), ("G", "B", "D")] * 2
    melodie = ("G5..E5..G5..A5..|C6..B5..A5..E5..|F5..A5..C6..A5..|B5..G5..D5..G5..|"
               "G5..G5E5G5..C6..|E6..D6..C6..A5..|A5..C6..D6..C6..|B5..D6..G5......").split("|")
    for m, (ak, mel) in enumerate(zip(akkoorden, melodie)):
        t0 = m * 16 * s16
        for i in range(16):
            t = t0 + i * s16
            noot = ak[i % 3] + ("4" if i % 6 < 3 else "5")
            s.toon(t, freq(noot), s16 * .9, .05, duty=.25)
            if i % 4 == 0:
                s.kick(t, .35)
            if i % 4 == 2:
                s.ruis(t, .03, .12)
                s.driehoek(t, freq(ak[0] + "3"), s16 * 1.6, .28)
            if i % 8 == 4:
                s.ruis(t, .11, .2, 2)
            if i % 4 == 0:
                s.driehoek(t, freq(ak[0] + "2"), s16 * 1.8, .34)
        for i in range(0, len(mel), 2):
            n = mel[i:i + 2]
            if n != "..":
                s.toon(t0 + i // 2 * 2 * s16, freq(n), s16 * 3, .11, vibrato=.006)
    return s


def _denk():
    """Spannende nadenkmuziek, 20 seconden, met tikkende klok."""
    s = Spoor(20)
    bas = ["A2", "A2", "F2", "F2", "D3", "D3", "E3", "E3"]
    riff = ["A4", "C5", "E5", "C5", "B4", "C5", "A4", "E4"]
    for i in range(80):
        t = i * .25
        b = bas[i // 10 % 8]
        if i % 2 == 0:
            s.driehoek(t, freq(b), .2, .36)
        s.ruis(t, .015, .12 if i % 2 else .2)
        if i % 4 == 0:
            s.kick(t, .22)
        verschuif = {"A2": 0, "F2": -4, "D3": 5, "E3": 7}[b]
        s.toon(t, freq(riff[i * 3 % 8]) * 2 ** (verschuif / 12), .2, .06, duty=.25)
    return s


def _reeks(noten, stap, vol=.2, duty=.5, lang=1.4, extra=.5):
    s = Spoor(len(noten) * stap + extra)
    for i, n in enumerate(noten):
        if n:
            for f in n.split("+"):
                s.toon(i * stap, freq(f), stap * lang, vol / len(n.split("+")) ** .5, duty)
    return s


def _toeter(f):
    s = Spoor(.5)
    for t, d in ((0, .13), (.18, .3)):
        s.toon(t, f, d, .2, .3, uitsterf=.2)
        s.toon(t, f * 1.26, d, .2, .3, uitsterf=.2)
    return s


def _roffel():
    s = Spoor(3.2)
    for i in range(100):
        s.ruis(i * .03, .05, .08 + .0035 * i, 2)
    return s


def _gong():
    s = Spoor(1.6)
    for f, v in ((110, .2), (165, .14), (277, .1), (412, .08)):
        s.driehoek(0, f, 1.5, v)
        s.toon(0, f, 1.5, v * .6)
    s.ruis(0, .2, .3)
    return s


def _modem():
    s = Spoor(2.4)
    for i, (a, b) in enumerate([(697, 1209), (770, 1336), (852, 1477), (941, 1336)] * 2):
        s.toon(i * .09, a, .07, .1)
        s.toon(i * .09, b, .07, .1)
    s.toon(.9, 2100, .4, .1, uitsterf=0)
    s.toon(1.3, 1200, .3, .1, uitsterf=0, vibrato=.5)
    s.ruis(1.6, .8, .25)
    return s


def _val():
    s = Spoor(1.0)
    s.toon(0, 300, .3, .2, glij=-250)
    s.toon(.32, 230, .6, .2, glij=-220)
    return s


def _glij():
    s = Spoor(.7)
    s.toon(0, 200, .6, .16, duty=.3, glij=1900)
    s.ruis(0, .6, .08)
    return s


def _winnaar():
    s = _reeks(["C5+E4", "", "C5+E4", "C5+E4", "C5+E4", "", "E5+G4", "", "C5+E4", "", "E5+G4", "",
                "G5+C5+E5", "", "", "", "A5+F5+C5", "", "G5+E5+C5", "", "F5+D5", "", "E5+C5", "",
                "C6+G5+E5+C5", "", "", "", "", ""], .125, .26, lang=1.9, extra=1.2)
    for i in range(0, 30, 2):
        s.kick(i * .125, .3)
        s.ruis(i * .125 + .125, .06, .12)
    for i in range(24):
        s.toon(3 + i * .05, freq(["C5", "E5", "G5", "C6"][i % 4]), .06, .08, .25)
    return s


EFFECTEN = {
    "lobby": _lobby, "denk": _denk, "modem": _modem, "gong": _gong, "roffel": _roffel,
    "winnaar": _winnaar, "val": _val, "glij": _glij,
    "start": lambda: _reeks(["G4", "C5", "E5", "G5", "", "E5", "G5+C5+E5"], .11, .24, extra=.8),
    "goed": lambda: _reeks(["C5", "E5", "G5", "C6+E5+G5"], .09, .24, extra=.7),
    "erbij": lambda: _reeks(["E5", "B5"], .06, .16, .25, extra=.1),
    "stem": lambda: _reeks(["A5"], .03, .1, .25, extra=.04),
    "tik": lambda: _reeks(["A5"], .06, .2, extra=.05),
    "stand": lambda: _reeks(["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5", "D5", "E5"], .06, .14, .25),
    "plaats": lambda: _reeks(["G4+C5", "", "E5+G5+C5"], .12, .24, extra=.6),
    "toeter0": lambda: _toeter(311), "toeter1": lambda: _toeter(370), "toeter2": lambda: _toeter(233),
}


class Geluid:
    def __init__(self, aan=True):
        self.aan = aan
        self.stem = False                # gesproken commentaar (macOS: 'say')
        self.map = None
        self.klaar = set()
        self.bezig = []                  # losse effecten
        self.muziek_naam = None
        self.muziek_proc = None
        self.speler = None
        if shutil.which("afplay"):
            self.speler = lambda p, v: ["afplay", "-v", str(v), p]
        elif shutil.which("paplay"):
            self.speler = lambda p, v: ["paplay", "--volume=%d" % int(65536 * v), p]
        elif shutil.which("aplay"):
            self.speler = lambda p, v: ["aplay", "-q", p]
        elif shutil.which("ffplay"):
            self.speler = lambda p, v: ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet",
                                        "-volume", str(int(v * 100)), p]
        self.say = self._zoek_stem()
        if self.speler and aan:
            self.map = tempfile.mkdtemp(prefix="kernelpaniek-")
            atexit.register(self.stop)
            threading.Thread(target=self._bak, daemon=True).start()

    @staticmethod
    def _zoek_stem():
        if not shutil.which("say"):
            return None
        try:
            uit = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            return None
        stemmen = [r.split()[0] for r in uit.splitlines() if " nl_" in r]
        return "Ellen" if "Ellen" in stemmen else stemmen[0] if stemmen else None

    def _bak(self):
        for naam in sorted(EFFECTEN, key=lambda n: (n != "erbij", n not in ("toeter0", "lobby"))):
            try:
                EFFECTEN[naam]().bewaar(os.path.join(self.map, naam + ".wav"))
            except OSError:
                return
            self.klaar.add(naam)

    def _start(self, cmd):
        try:
            return subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
        except OSError:
            return None

    def speel(self, naam, vol=.8):
        self.bezig = [p for p in self.bezig if p.poll() is None]
        if self.aan and self.speler and naam in self.klaar and len(self.bezig) < 10:
            p = self._start(self.speler(os.path.join(self.map, naam + ".wav"), vol))
            if p:
                self.bezig.append(p)

    def muziek(self, naam):
        if naam != self.muziek_naam:
            self.muziek_naam = naam
            self._stop_muziek()

    def _stop_muziek(self):
        if self.muziek_proc and self.muziek_proc.poll() is None:
            self.muziek_proc.terminate()
        self.muziek_proc = None

    def tik(self):
        """Regelmatig oproepen: houdt de achtergrondmuziek in een lus."""
        n = self.muziek_naam
        if self.aan and self.speler and n in self.klaar and \
                (self.muziek_proc is None or self.muziek_proc.poll() is not None):
            self.muziek_proc = self._start(self.speler(os.path.join(self.map, n + ".wav"), .45))

    def zeg(self, tekst):
        if self.aan and self.stem and self.say:
            p = self._start(["say", "-v", self.say, " " + tekst])
            if p:
                self.bezig.append(p)

    def schakel(self):
        self.aan = not self.aan
        if not self.aan:
            self._stop_muziek()
            for p in self.bezig:
                if p.poll() is None:
                    p.terminate()

    def stop(self):
        self.aan = False
        self._stop_muziek()
        for p in self.bezig:
            if p.poll() is None:
                p.terminate()
        if self.map:
            shutil.rmtree(self.map, ignore_errors=True)
            self.map = None
