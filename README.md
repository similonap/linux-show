# KERNEL PANIEK! — De Grote Bash-Foutenshow

Een Kahoot-achtige kwis in 90's ANSI-stijl over de klassieke fouten uit Linux labo 6 t.e.m. 9.
Jouw terminal is het grote scherm, de studenten stemmen via **telnet**.
Enkel Python 3.8+ nodig (macOS, Linux of WSL), geen installatie.

## Starten

    python3 kwis.py

- Zet je terminal op minstens **80x24** en vergroot je lettertype (Cmd/Ctrl en +) voor de beamer.
- Op het scherm staat wat de studenten moeten typen: `telnet <ip-adres> 2323`
- Eerst alleen proberen? `python3 kwis.py --demo` speelt de show met nepkandidaten.

## Toetsen voor de presentator

| Toets | Actie |
|---|---|
| Spatie / Enter | volgende stap (start, vraag openen, stemming sluiten, tussenstand, ...) |
| 6 7 8 9 | labo aan/uit (in de lobby) |
| + en - | aantal vragen per labo (in de lobby) |
| + | 10 seconden extra (tijdens een vraag) |
| M / V | geluid / gesproken commentaar aan of uit (stem: enkel macOS) |
| T | toeters van de studenten toelaten of afpakken |
| K | een kandidaat buitenzwieren |
| N | nieuw spel (na het podium) |
| Q | stoppen |

## Voor de studenten

- `A B C D` (of `1 2 3 4`) = stemmen, `J` = joker (1x per spel, dubbele punten), `spatie` = TOETER
- `Tab` = andere tekenset bij rare tekens, `*` = piepjes aan/uit, `Ctrl+C` = weg
- Verbinding kwijt? Opnieuw inloggen met dezelfde naam: de score blijft staan.
- Geen telnet? `sudo apt install telnet`. Op Windows werkt PuTTY ook (type: Telnet).

## Punten

500 tot 1000 punten per juist antwoord (sneller = meer), +100 per vraag in een reeks (max +500),
x2 met de joker en x2 in de finale. Na afloop staan de scores en de moeilijkste vragen als
csv in `resultaten/`.

## Vragen aanpassen

Alles staat in `vragen.py`, met uitleg bovenaan. Controleer daarna met `python3 kwis.py --check`.

## Lukt verbinden niet?

- Iedereen moet op hetzelfde netwerk zitten. Schoolwifi blokkeert soms verkeer tussen toestellen:
  gebruik dan een eigen router/hotspot of een server.
- macOS vraagt de eerste keer of Python verbindingen mag ontvangen: kies *Sta toe*.
- Verkeerd IP-adres op het scherm? `--adres 10.0.0.5`
- Op een server: `python3 kwis.py --zonder-scherm --adres mijn.server.be`. De presentator logt dan
  ook in via telnet, met de code die getoond wordt. (Het geluid speelt enkel op de server zelf.)

Telnet is niet versleuteld: prima voor een kwis, maar typ er nooit een echt wachtwoord in.
Alle opties: `python3 kwis.py --help`
