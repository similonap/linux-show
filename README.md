# KERNEL PANIEK! — De Grote Bash-Foutenshow

Een Kahoot-achtige quiz in 90's ANSI-stijl over de klassieke fouten uit Linux labo 6 t.e.m. 9.
Jouw terminal is het grote scherm, de studenten stemmen mee via **telnet**.

## Snel starten

```bash
git clone https://github.com/similonap/linux-show.git
cd linux-show
python3 quiz.py
```

Studenten typen daarna in hun eigen terminal wat er op het grote scherm staat:

```bash
telnet <ip-adres> 2323
```

Zijn ze binnen? Druk op **spatie** en de show begint.

## Stap voor stap

### 1. Wat heb je nodig?

| | Nodig |
|---|---|
| **Presentator** | Python 3.8 of hoger op macOS, Linux of Windows met WSL. Geen extra pakketten. |
| **Studenten** | een telnet-client en een terminal van minstens 80x24 |
| **Netwerk** | iedereen moet jouw computer kunnen bereiken op poort 2323 |

Controleer je Python-versie met `python3 --version`.

Telnet installeren:

| Systeem | Hoe |
|---|---|
| Ubuntu / Debian | `sudo apt install telnet` |
| macOS | `brew install telnet` |
| Windows | [PuTTY](https://www.putty.org), met verbindingstype *Telnet* en poort 2323 |

### 2. Probeer het eerst alleen

```bash
python3 quiz.py --demo
```

De show speelt zichzelf met 14 nepkandidaten en begint na 20 seconden (of druk op spatie).
Stoppen doe je met `Q` en dan `J`.

### 3. Start de echte show

```bash
python3 quiz.py
```

- Je terminal moet minstens **80x24** zijn. Vergroot je lettertype (Cmd of Ctrl en +) voor de beamer.
- Vraagt macOS of Python verbindingen mag ontvangen? Kies *Sta toe*.
- Op een Mac voorkomt `caffeinate -d python3 quiz.py` dat je scherm in slaap valt.
- Geluid op Linux vraagt `paplay`, `aplay` of `ffplay`. Zonder speelt de show gewoon stil.

### 4. Laat de studenten inloggen

Ze typen het telnet-commando van het grote scherm, kiezen een naam en drukken op Enter.
Later binnenkomen kan ook nog.

### 5. Speel!

Druk telkens op **spatie** voor de volgende stap. Een standaardspel telt 19 vragen en duurt
ongeveer een halfuur: 90 seconden per vraag, of korter zodra iedereen gestemd heeft. Na afloop staan de scores en de moeilijkste vragen als csv in `resultaten/`.

## Toetsen voor de presentator

| Toets | Actie |
|---|---|
| Spatie / Enter | volgende stap (start, vraag openen, stemming sluiten, tussenstand, ...) |
| 6 7 8 9 | labo aan/uit (in de lobby) |
| + en - | aantal vragen per labo (in de lobby) |
| + | 10 seconden extra (tijdens een vraag) |
| M / V | geluid / gesproken commentaar aan of uit (stem: enkel macOS) |
| X | kerstmodus aan of uit (X-mas) |
| T | toeters van de studenten toelaten of afpakken |
| K | een kandidaat buitenzwieren |
| N | nieuw spel (na het podium) |
| Q | stoppen |

## Toetsen voor de studenten

| Toets | Actie |
|---|---|
| A B C D of 1 2 3 4 | stemmen |
| J | joker inzetten of terugnemen |
| Spatie | TOETER (niet tijdens een vraag) |
| Tab | andere tekenset, bij rare tekens op het scherm |
| * | piepjes aan/uit |
| Ctrl+C | de show verlaten |

Verbinding kwijt? Opnieuw inloggen met dezelfde naam: de score blijft staan.

## Puntentelling

- **Juist antwoord:** 500 tot 1000 punten, sneller is meer.
- **Reeks:** +100 voor elke volgende juiste op rij, tot maximaal +500.
- **Joker** (1x per spel, niet in de finale): juist = basispunten x2, fout of te laat = -500.
  Je score kan dus onder nul gaan. De straf wijzig je met `JOKER_STRAF` in `spel.py`.
- **Finale:** alle punten x2.

## Opties

| Optie | Betekenis |
|---|---|
| `--demo` | demo met nepkandidaten, loopt vanzelf |
| `--per-labo 6` | aantal vragen per labo (standaard 4) |
| `--tijd 60` | seconden bedenktijd per vraag (standaard 90) |
| `--poort 2424` | andere poort (standaard 2323) |
| `--adres 10.0.0.5` | IP-adres of naam die op het grote scherm komt |
| `--bots 5` | vul aan met nepkandidaten |
| `--auto` | de show loopt door zonder presentator |
| `--stil` | geen geluid |
| `--simpel` | 16 kleuren, voor oudere terminals |
| `--kerst` | kerstthema: sneeuw, lichtjes en Tux met een muts (enkel visueel) |
| `--geen-resultaten` | geen csv-bestanden bewaren |

De volledige lijst: `python3 quiz.py --help`

## Op een server draaien

Handig als het schoolnetwerk verkeer tussen laptops blokkeert. Zet eerst poort 2323 (TCP) open
in de firewall van je server. Daarna kan het op twee manieren, met `mijn.server.be` als voorbeeld:

**Via SSH:** log in op de server, start de show en projecteer dat venster.

```bash
python3 quiz.py --adres mijn.server.be --stil
```

**Zonder scherm:** enkel de server draait.

```bash
python3 quiz.py --zonder-scherm --adres mijn.server.be
```

Er verschijnt een geheime code. Doe daarna zelf ook `telnet mijn.server.be 2323` en log in met die
code als naam: dan krijg je het grote scherm en de bediening. Stoppen doe je met `Q` en dan `J`.

In beide gevallen heb je geen muziek: die speelt af op de server, niet op je laptop.
Telnet is niet versleuteld, dus typ er nooit een echt wachtwoord in.

## Lukt het niet?

| Probleem | Oplossing |
|---|---|
| `Connection refused` | Draait de show? Kloppen het IP-adres en de poort? |
| Telnet blijft hangen op `Trying...` | Niet hetzelfde netwerk, of wifi/firewall blokkeert. Probeer een hotspot of een server. |
| Verkeerd IP-adres op het scherm | Start met `--adres <juiste adres>` |
| `Kan poort 2323 niet openen` | De show draait al ergens. Sluit die, of kies `--poort 2424`. |
| `TE KLEIN!` | Maak het venster groter of het lettertype kleiner. |
| Rare tekens | Student: druk op Tab. Presentator: start met `--simpel`. |

Er gaat iets anders mis? Kijk in `quiz.log`.

## Vragen aanpassen

Alle vragen staan in `vragen.py`, met uitleg bovenaan. Controleer ze na een wijziging:

```bash
python3 quiz.py --check
```
