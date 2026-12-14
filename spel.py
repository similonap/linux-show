"""
spel.py - de spelregels: fases, punten, jokers, bots en resultaten.

Verloop:  lobby -> ronde -> (lees -> vraag -> onthul -> stand)* -> podium
"""

import csv
import os
import random
import time

from vragen import RONDES, VRAGEN

KLEUREN = [51, 226, 201, 46, 208, 219, 123, 190, 203, 159, 222, 141, 84, 215, 87, 213]
BOTNAMEN = ["nobody", "www-data", "sudo_sam", "chmod777", "vim_victor", "emacs_els", "pipo_pipe",
            "grep_greet", "daemon", "bash_bart", "nano_nele", "root_rita", "cron_chris", "tar_tom",
            "kernel_kim", "ping_pol", "echo_echo", "awk_anke", "loop_loes", "swap_stef", "fi_fien",
            "esac_case", "null_nico", "tty_tine", "mount_mo", "kill_karel", "uptime_an", "sed_seppe"]

JOKER_STRAF = 500          # fout of te laat met joker: zoveel punten eraf (mag onder nul)

TOETER_FASES = ("lobby", "ronde", "onthul", "stand", "podium")


class Speler:
    def __init__(self, naam, kleur, bot=False):
        self.naam, self.kleur, self.bot = naam, kleur, bot
        self.client = None
        self.toeters = 0
        self.laatste_toet = 0.0
        self.reset()

    def reset(self):
        self.punten = self.vorige_punten = 0
        self.rang = 0                          # zoals getoond (zonder punten: gedeeld laatste)
        self.plek = self.vorige_plek = 0       # unieke plaats in de lijst, voor de animatie
        self.reeks = self.beste_reeks = 0
        self.goed = self.fout = 0
        self.reactie = []
        self.joker_over = True
        self.nieuwe_vraag()

    def nieuwe_vraag(self):
        self.antwoord = None
        self.antwoord_t = 0.0
        self.joker_nu = False
        self.winst = 0
        self.bonus = 0
        self.juist = False

    @property
    def online(self):
        return self.bot or self.client is not None


class Spel:
    def __init__(self, geluid, adres, poort, per_ronde=4, auto=False, bots=0, resultaten=None, tijd=90):
        self.geluid = geluid
        self.adres, self.poort = adres, poort
        self.auto = auto
        self.resultaten = resultaten
        self.spelers = {}                      # naam.lower() -> Speler, in volgorde van login
        self.labos = {6, 7, 8, 9}
        self.per_ronde = per_ronde
        self.toeter_aan = True
        self.toets = []                        # (tijd, naam, kleur, x, y)
        self.melding = ("", 0.0)
        self.gebruikt = set()
        self.statistiek = []
        self.vragen = []
        self.idx = -1
        self.tijd = self.standaard_tijd = tijd
        self.bonus_tijd = 0
        self.stap = 0
        self.ontploft = 0                      # aantal jokers dat bij deze vraag sneuvelde
        self.laatste_tel = 0
        self.laatste_toetgeluid = self.laatste_modem = 0.0
        self.volgorde = list(range(4))
        self.fase = "lobby"
        self.t0 = time.monotonic()
        self.geluid.muziek("lobby")
        for naam in random.sample(BOTNAMEN, min(bots, len(BOTNAMEN))):
            self.voeg_toe(naam, bot=True)

    # ---------------------------------------------------------------- hulpjes
    def t(self):
        return time.monotonic() - self.t0

    def naar(self, fase):
        self.fase = fase
        self.t0 = time.monotonic()
        self.stap = 0

    def meld(self, s):
        self.melding = (s, time.monotonic())

    @property
    def vraag(self):
        return self.vragen[self.idx] if 0 <= self.idx < len(self.vragen) else None

    @property
    def dubbel(self):
        return bool(self.vraag and self.vraag["ronde"] == "F")

    def online(self):
        return [s for s in self.spelers.values() if s.online]

    def klassement(self):
        return sorted(self.spelers.values(), key=lambda s: (-s.punten, sum(s.reactie), s.naam.lower()))

    def stemmen(self):
        n = [0, 0, 0, 0]
        for s in self.spelers.values():
            if s.antwoord is not None:
                n[s.antwoord] += 1
        return n

    def rest(self):
        return max(0.0, self.tijd + self.bonus_tijd - self.t())

    def aantal_vragen(self):
        n = sum(min(self.per_ronde, sum(1 for v in VRAGEN if v["labo"] == l and not v["finale"]))
                for l in self.labos)
        return n + min(3, sum(1 for v in VRAGEN if v["finale"] and v["labo"] in self.labos))

    # ---------------------------------------------------------------- spelers
    def voeg_toe(self, naam, bot=False):
        s = Speler(naam, KLEUREN[len(self.spelers) % len(KLEUREN)], bot)
        self.spelers[naam.lower()] = s
        self.rangschik()
        self.geluid.speel("erbij", .6)
        self.meld("%s is ingelogd!" % naam)
        return s

    def verwijder(self, speler):
        self.spelers.pop(speler.naam.lower(), None)
        if speler.client:
            speler.client.schop()
        self.rangschik()

    def rangschik(self):
        lijst = self.klassement()
        scoorders = sum(s.punten > 0 for s in lijst)
        for i, s in enumerate(lijst, 1):
            s.plek, s.rang = i, i if s.punten else scoorders + 1

    def stem(self, speler, keuze):
        if self.fase != "vraag" or speler.antwoord is not None or self.rest() <= 0:
            return False
        if not 0 <= keuze < len(self.vraag["opties"]):
            return False
        speler.antwoord = keuze
        speler.antwoord_t = min(self.t(), self.tijd + self.bonus_tijd)
        self.geluid.speel("stem", .4)
        return True

    def joker(self, speler):
        """Inzetten of terugnemen; kan tot je stemt, en niet in de finale (die telt al dubbel)."""
        if self.fase in ("lees", "vraag") and speler.antwoord is None and not self.dubbel:
            if speler.joker_nu:
                speler.joker_nu, speler.joker_over = False, True
            elif speler.joker_over:
                speler.joker_nu, speler.joker_over = True, False

    def laatste_jokerkans(self):
        return self.idx + 1 >= len(self.vragen) or self.vragen[self.idx + 1]["ronde"] == "F"

    def toeter(self, speler):
        nu = time.monotonic()
        if not self.toeter_aan or self.fase not in TOETER_FASES or nu - speler.laatste_toet < .8:
            return False
        if self.fase == "podium" and self.t() < 10:    # niet door de ontknoping toeteren
            return False
        speler.laatste_toet = nu
        speler.toeters += 1
        self.toets = [t for t in self.toets if nu - t[0] < 1.4][-9:]
        self.toets.append((nu, speler.naam, speler.kleur, random.random(), random.random()))
        if nu - self.laatste_toetgeluid > .22:
            self.laatste_toetgeluid = nu
            self.geluid.speel("toeter%d" % random.randrange(3), .6)
        return True

    # ---------------------------------------------------------------- verloop
    def stel_samen(self):
        """Kiest de vragen, liefst geen die in een vorig spel al aan bod kwamen."""
        def kies(bak, n):
            vers = [v for v in bak if v["vraag"] not in self.gebruikt]
            oud = [v for v in bak if v["vraag"] in self.gebruikt]
            random.shuffle(vers)
            random.shuffle(oud)
            return (vers + oud)[:n]
        uit = []
        for labo in sorted(self.labos):
            for v in kies([v for v in VRAGEN if v["labo"] == labo and not v["finale"]], self.per_ronde):
                uit.append(dict(v, ronde=labo))
        for v in kies([v for v in VRAGEN if v["finale"] and v["labo"] in self.labos], 3):
            uit.append(dict(v, ronde="F"))
        for v in uit:
            self.gebruikt.add(v["vraag"])
            juist = v["opties"][0]
            opties = sorted(v["opties"]) if v["rij"] else random.sample(v["opties"], len(v["opties"]))
            v["opties"], v["juist"] = opties, opties.index(juist)
        return uit

    def ronde_info(self):
        r = self.vraag["ronde"]
        nrs = list(dict.fromkeys(v["ronde"] for v in self.vragen))
        return (nrs.index(r) + 1, len(nrs)) + RONDES[r]

    def begin(self):
        if not self.online():
            self.meld("Nog niemand ingelogd! Een show zonder kandidaten?")
            self.geluid.speel("val")
            return
        if not self.labos:
            self.meld("Kies minstens één labo (toets 6, 7, 8 of 9)")
            return
        self.vragen = self.stel_samen()
        self.statistiek = []
        for s in self.spelers.values():
            s.reset()
        self.rangschik()
        self.idx = -1
        self.volgende_vraag()

    def volgende_vraag(self):
        vorige = self.vraag["ronde"] if self.vraag else None
        self.idx += 1
        for s in self.spelers.values():
            s.nieuwe_vraag()
            s.vorige_punten, s.vorige_plek = s.punten, s.plek
        if self.idx >= len(self.vragen):
            self.idx = len(self.vragen) - 1
            self.rangschik()
            self.naar("podium")
            self.geluid.muziek(None)
            self.geluid.speel("roffel")
            self.geluid.zeg("En op de derde plaats")
            self.bewaar()
        elif self.vraag["ronde"] != vorige:
            self.naar("ronde")
            self.geluid.muziek(None)
            self.geluid.speel("start")
            self.geluid.zeg(self.ronde_info()[2] + ". " + self.ronde_info()[4])
        else:
            self.lees()

    def lees(self):
        self.naar("lees")
        self.tijd, self.bonus_tijd = self.vraag["tijd"] or self.standaard_tijd, 0
        self.geluid.muziek(None)
        self.geluid.speel("glij", .6)
        self.geluid.zeg("Vraag %d" % (self.idx + 1))

    def leestijd(self):
        return 3.5 + .5 * len(self.vraag["code"].split("\n"))

    def open_stemming(self):
        self.naar("vraag")
        self.laatste_tel = 99
        self.geluid.muziek("denk")
        for s in self.spelers.values():
            if s.client:
                s.client.bel()
            if s.bot:
                s.bot_t = random.uniform(.15, .8) * min(30, self.tijd)
                s.bot_keuze = self.vraag["juist"] if random.random() < .35 + hash(s.naam) % 50 / 100 \
                    else random.randrange(len(self.vraag["opties"]))
                if s.joker_over and random.random() < .12:
                    self.joker(s)

    def sluit_stemming(self):
        v = self.vraag
        tijd = self.tijd + self.bonus_tijd
        self.ontploft = 0
        for s in self.spelers.values():
            if s.antwoord == v["juist"]:
                s.juist = True
                s.reeks += 1
                s.beste_reeks = max(s.reeks, s.beste_reeks)
                s.goed += 1
                s.reactie.append(s.antwoord_t)
                basis = int(round((1000 - 500 * s.antwoord_t / tijd) / 10) * 10)
                s.bonus = min(s.reeks - 1, 5) * 100
                s.winst = (basis * (2 if s.joker_nu else 1) + s.bonus) * (2 if self.dubbel else 1)
                s.punten += s.winst
            else:
                s.reeks = 0
                s.fout += 1
                if s.joker_nu:
                    s.winst = -JOKER_STRAF
                    s.punten += s.winst
                    self.ontploft += 1
            if s.client:
                s.client.bel(1 if s.juist else 2)
        self.rangschik()
        st = self.stemmen()
        publiek = max(1, sum(st), len(self.online()))
        self.statistiek.append(dict(labo=v["labo"], vraag=v["vraag"], juist=st[v["juist"]],
                                    gestemd=sum(st), spelers=publiek,
                                    populairste_fout=self._populairste_fout(v, st)))
        self.naar("onthul")
        self.geluid.muziek(None)
        deel = st[v["juist"]] / publiek
        self.geluid.speel("goed" if deel >= .4 else "val")
        self.geluid.zeg("Amai! Niemand juist!" if not st[v["juist"]] else
                        "Fantastisch! Goed gedaan allemaal!" if deel > .8 else
                        "Het juiste antwoord is %s" % "ABCD"[v["juist"]])

    @staticmethod
    def _populairste_fout(v, st):
        fout = [(n, i) for i, n in enumerate(st) if i != v["juist"] and n]
        return v["opties"][max(fout)[1]] if fout else ""

    def volgende(self):
        """De presentator duwt op SPATIE."""
        f = self.fase
        if self.t() < (2 if f == "vraag" else .5):     # per ongeluk dubbel geduwd
            return
        if f == "lobby":
            self.begin()
        elif f == "ronde":
            self.lees()
        elif f == "lees":
            self.open_stemming()
        elif f == "vraag":
            self.geluid.speel("gong")
            self.sluit_stemming()
        elif f == "onthul":
            if self.t() > .8:
                self.naar("stand")
                self.geluid.speel("stand")
        elif f == "stand":
            if self.t() > .5:
                self.volgende_vraag()

    def opnieuw(self):
        for k, s in list(self.spelers.items()):
            if not s.online:
                del self.spelers[k]
            s.reset()
            s.toeters = 0
        self.vragen, self.idx = [], -1
        self.rangschik()
        self.naar("lobby")
        self.geluid.muziek("lobby")

    def tik(self):
        """Wordt zo'n 15 keer per seconde opgeroepen."""
        t, f = self.t(), self.fase
        self.geluid.tik()
        if f == "ronde" and t > 7:
            self.lees()
        elif f == "lees" and t > self.leestijd():
            self.open_stemming()
        elif f == "vraag":
            for s in self.spelers.values():
                if s.bot and s.antwoord is None and t > s.bot_t:
                    self.stem(s, s.bot_keuze)
            rest = self.rest()
            sec = int(rest) + 1
            if sec <= 5 and sec != self.laatste_tel and rest > 0:
                self.laatste_tel = sec
                self.geluid.speel("tik")
            actief = self.online()
            if rest <= 0:
                self.geluid.speel("gong")
                self.sluit_stemming()
            elif actief and all(s.antwoord is not None for s in actief) and t > 1.5:
                self.sluit_stemming()
        elif f == "podium":
            wie = self.klassement()
            for i, (wanneer, plaats) in enumerate(((3, 3), (6, 2), (10, 1))):
                if self.stap == i and t >= wanneer:
                    self.stap += 1
                    naam = wie[plaats - 1].naam if len(wie) >= plaats else "niemand"
                    self.geluid.speel("winnaar" if plaats == 1 else "plaats", 1)
                    if plaats == 1:
                        self.geluid.zeg("De winnaar is %s! Proficiat!" % naam)
                        for s in self.spelers.values():
                            if s.client:
                                s.client.bel(3)
                    else:
                        self.geluid.speel("roffel", .7)
                        self.geluid.zeg(naam)
            if self.auto and t > 40:
                self.opnieuw()
        if self.auto:
            if f == "lobby" and t > 20 and self.online():
                self.begin()
            elif (f == "onthul" and t > 13) or (f == "stand" and t > 6):
                self.volgende()
        if f in ("lobby", "stand", "onthul") or (f == "podium" and t > 12):
            for s in self.spelers.values():
                if s.bot and random.random() < .0025:
                    self.toeter(s)

    # ---------------------------------------------------------------- einde
    def prijzen(self):
        """De troostprijzen en eretitels."""
        sp = [s for s in self.spelers.values()]
        uit = []
        snel = [(sum(s.reactie) / len(s.reactie), s) for s in sp if len(s.reactie) >= 2]
        if snel:
            g, s = min(snel, key=lambda x: x[0])
            uit.append(("SNELSTE VINGER", s.naam, "gemiddeld %.1f seconden" % g))
        if sp:
            s = max(sp, key=lambda s: s.beste_reeks)
            if s.beste_reeks > 1:
                uit.append(("LANGSTE REEKS", s.naam, "%d juiste antwoorden op rij" % s.beste_reeks))
            s = max(sp, key=lambda s: s.toeters)
            if s.toeters:
                uit.append(("GOUDEN TOETER", s.naam, "%d keer getoeterd" % s.toeters))
        st = [x for x in self.statistiek if x["gestemd"]]
        if st:
            x = min(st, key=lambda x: x["juist"] / x["spelers"])
            uit.append(("STRUIKELVRAAG", "labo %s" % x["labo"],
                        "slechts %d van de %d juist" % (x["juist"], x["spelers"])))
        return uit

    def bewaar(self):
        if not self.resultaten:
            return
        try:
            os.makedirs(self.resultaten, exist_ok=True)
            basis = os.path.join(self.resultaten, time.strftime("quiz-%Y%m%d-%H%M%S"))
            with open(basis + "-spelers.csv", "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["plaats", "naam", "punten", "juist", "fout of geen antwoord", "langste reeks", "toeters"])
                for s in self.klassement():
                    w.writerow([s.rang, s.naam, s.punten, s.goed, s.fout, s.beste_reeks, s.toeters])
            with open(basis + "-vragen.csv", "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["labo", "vraag", "juist", "gestemd", "spelers", "meest gekozen fout"])
                for x in sorted(self.statistiek, key=lambda x: x["juist"] / max(1, x["spelers"])):
                    fout = x["populairste_fout"]
                    if fout[:1] in ("=", "+", "-", "@"):      # anders leest Excel het als formule
                        fout = "'" + fout
                    w.writerow([x["labo"], x["vraag"], x["juist"], x["gestemd"], x["spelers"], fout])
            self.meld("Resultaten bewaard in de map resultaten/")
        except OSError as e:
            self.meld("Bewaren mislukt: %s" % e)
