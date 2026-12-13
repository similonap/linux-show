"""
vragen.py - de vragenbank van KERNEL PANIEK!

Zelf een vraag toevoegen? Kopieer een blok en pas het aan:

    V(labo, "De vraag?", "code (mag leeg zijn)",
      ["JUISTE antwoord EERST", "fout", "fout", "fout"],
      "Uitleg die bij het juiste antwoord verschijnt.")

  - Het juiste antwoord staat altijd als EERSTE; de show schudt zelf door elkaar.
  - rij=True    : niet schudden maar sorteren (handig voor "Regel 1, Regel 2, ...")
  - fout=3      : regel 3 van de code licht rood op bij de onthulling
  - tijd=40     : aantal seconden bedenktijd (standaard 30)
  - finale=True : komt in de finaleronde, voor dubbele punten

Limieten (80x24!): code max 8 regels van 48 tekens, antwoord max 46 tekens,
vraag max 2 regels, uitleg max 4 regels. Controleer met:  python3 kwis.py --check
"""

RONDES = {
    6: ("HET SCRIPT", "shebang, chmod, ./ en omleidingen",
        "Welkom bij ronde SCRIPT! Zonder uitvoerrechten geen prijzen, beste mensen!"),
    7: ("VARIABELE MISERIE", "variabelen, read en if then else fi",
        "Spaties rond het is-gelijk-teken? Daar krijgt Tux spontaan veren van!"),
    8: ("LUSTIGE LUSSEN", "case, alias, tput, while en until",
        "Loop geen risico! Of net wel. Ctrl+C staat klaar in de coulissen."),
    9: ("FOR DE WINST", "for, break, functies en 2>",
        "Voor elke kandidaat in de lijst: do... je best! Done."),
    "F": ("DE FINALE", "alles door elkaar, DUBBELE PUNTEN",
          "Dit is het moment! Alles telt DUBBEL! Ook de tranen!"),
}

VRAGEN = []


def V(labo, vraag, code, opties, uitleg, fout=0, rij=False, tijd=30, finale=False):
    VRAGEN.append(dict(labo=labo, vraag=vraag, code=code.strip("\n"), opties=opties,
                       uitleg=uitleg, fout=fout, rij=rij, tijd=tijd, finale=finale))


# ==========================================================================
#  LABO 6 - scripts, nano, ; && || > >> |
# ==========================================================================
V(6, "Je eerste script is klaar, maar bash weigert dienst. Wat ben je vergeten?", """
$ nano mijnscript.sh
$ ./mijnscript.sh
bash: ./mijnscript.sh: Permission denied
""", ["chmod +x mijnscript.sh", "sudo apt install mijnscript", "De extensie moet .bash zijn",
      "Het script moet in /bin staan"],
  "Een nieuw bestand krijgt nooit vanzelf uitvoerrechten. Dit is veruit de meest voorkomende "
  "labofout: chmod +x mijnscript.sh lost het op.", fout=3)

V(6, "Het script staat in deze map en heeft uitvoerrechten. Waarom vindt bash het niet?", """
$ ls
mijnscript.sh
$ mijnscript.sh
bash: mijnscript.sh: command not found
""", ["Er moet ./ voor de naam staan", "De shebang ontbreekt", "Je moet eerst clear uitvoeren",
      "ls heeft het bestand vergrendeld"],
  "Bash zoekt commando's enkel in de mappen van $PATH, en de huidige map hoort daar niet bij. "
  "Met ./mijnscript.sh zeg je: het staat hier.", fout=3)

V(6, "Welke eerste regel maakt er een correct bash script van?", "",
  ["#!/bin/bash", "!#/bin/bash", "#/bin/bash", "#!bin/bash"],
  "Hekje, uitroepteken, volledig pad. Bij #!bin/bash ontbreekt de eerste slash: dan zoekt Linux "
  "de map bin in je huidige map en krijg je 'bad interpreter'.", tijd=20)

V(6, "Wat staat er op het einde in lijst.txt?", """
#!/bin/bash
echo "een"  > lijst.txt
echo "twee" > lijst.txt
echo "drie" > lijst.txt
cat lijst.txt
""", ["Enkel: drie", "een, twee en drie", "Enkel: een", "Niets, het bestand is leeg"],
  "Eén > overschrijft telkens het hele bestand. Wil je tekst TOEVOEGEN, dan gebruik je >>. "
  "Eén tekentje verschil, en weg is je adres uit labo 7.", fout=4)

V(6, "De map test bestaat al. Wat verschijnt er op het scherm?", """
mkdir test && echo "gelukt" || echo "mislukt"
""", ["Een foutmelding, en dan: mislukt", "gelukt", "Enkel een foutmelding",
      "Eerst gelukt en dan mislukt"],
  "mkdir geeft een fout (File exists). Daarom wordt && overgeslagen en komt || in actie. "
  "De foutmelding van mkdir zelf blijft gewoon op het scherm staan.")

V(6, "Dit script maakt een map en een bestand. Wat toont ls op het einde?", """
#!/bin/bash
mkdir labo
touch bash1.txt
cd labo
ls
""", ["Niets: bash1.txt staat een map hoger", "bash1.txt", "labo en bash1.txt", "Een foutmelding"],
  "touch gebeurt VOOR de cd, dus bash1.txt belandt naast de map labo en niet erin. "
  "De volgorde van je commando's telt!", fout=3)

V(6, "Je wil de lijst pagina per pagina bekijken. Wat gebeurt er echt?", """
$ ls > more
""", ["Er ontstaat een bestand met de naam more", "ls toont alles pagina per pagina",
      "bash: more: Permission denied", "more wacht op een druk op de spatiebalk"],
  "> stuurt output naar een BESTAND, | stuurt output naar een COMMANDO. "
  "Je bedoelde dus: ls | more", fout=1)

V(6, "Wat heb je na dit commando in je map staan?", """
$ touch mijn script.sh
""", ["Twee bestanden: mijn en script.sh", "Eén bestand: mijn script.sh", "Eén bestand: mijn_script.sh",
      "Niets, dit geeft een foutmelding"],
  "Een spatie scheidt argumenten, dus touch krijgt twee namen. Gebruik mijn_script.sh, of zet "
  "aanhalingstekens rond een naam met spaties.", fout=1, tijd=20)

V(6, "Geschreven in Windows, gekopieerd naar Linux. Wat is hier aan de hand?", """
$ ./labo6.sh
bash: ./labo6.sh: /bin/bash^M: bad interpreter:
No such file or directory
""", ["Het bestand heeft Windows-regeleindes", "Bash is niet geïnstalleerd",
      "Je hebt geen uitvoerrechten", "De M staat voor: te veel Memory"],
  "Windows eindigt regels met CR+LF. Die onzichtbare CR (^M) plakt aan /bin/bash. Oplossing: "
  "schrijf je script in nano, of zet het om met dos2unix of sed -i 's/\\r$//'.", fout=2)

V(6, "In nano duw je Ctrl+X. Je krijgt deze vraag en drukt op N. En nu?", """
Save modified buffer?

 Y Yes
 N No           ^C Cancel
""", ["Al je wijzigingen zijn weg", "Nano bewaart en sluit af", "Nano blijft gewoon open",
      "Er wordt een New file gemaakt"],
  "N betekent: niet bewaren, wel afsluiten. Tik Y en bevestig de naam met Enter, of bewaar "
  "tussendoor met Ctrl+O. Je script doet nog altijd het oude? Vaak is dit de reden.", tijd=20)

V(6, "Je start dit script met ./ga.sh vanuit je home. Waar zit je terminal daarna?", """
#!/bin/bash
mkdir projecten
cd projecten
""", ["Nog altijd in je home", "In de map projecten", "In /bin", "De terminal sluit zich"],
  "Een script draait in een eigen child-process. De cd geldt enkel daarbinnen; als het script "
  "stopt, staat je terminal nog waar hij stond.", fout=3)

# ==========================================================================
#  LABO 7 - variabelen, read, if
# ==========================================================================
V(7, "Wat loopt er mis op regel 2?", """
#!/bin/bash
naam = "Tux"
echo "Dag $naam"
""", ["Er mogen geen spaties rond = staan", "Er moet een $ voor naam staan",
      "Tekst hoort tussen enkele quotes", "naam is een gereserveerd woord"],
  "Met spaties denkt bash dat naam een commando is: 'naam: command not found'. "
  "In C# mag het, in bash niet: naam=\"Tux\"", fout=2)

V(7, "Wat verschijnt er op het scherm?", """
#!/bin/bash
naam="Tux"
echo naam
""", ["naam", "Tux", "$naam", "Een lege regel"],
  "Zonder $ is naam gewoon een woord. Waarde TOEKENNEN doe je zonder $, waarde OPVRAGEN "
  "met $: echo $naam", fout=3, tijd=20)

V(7, "Let op de aanhalingstekens. Wat verschijnt er?", """
#!/bin/bash
naam="Tux"
echo 'Dag $naam!'
""", ["Dag $naam!", "Dag Tux!", "Dag !", "bash: naam: command not found"],
  "Tussen enkele quotes ' ' blijft alles letterlijk staan. Enkel tussen dubbele quotes "
  "\" \" vult bash je variabelen in.", fout=3, tijd=20)

V(7, "Je tikt netjes 'Jan' in, maar het script zegt enkel 'Dag'. Waar zit de fout?", """
#!/bin/bash
clear
read -p "Wat is je naam? " $naam
echo "Dag $naam"
""", ["Regel 3: naam moet hier zonder $", "Regel 4: $naam moet zonder $", "Regel 3: -p moet -s zijn",
      "Regel 2: clear wist de variabele"],
  "read wil de NAAM van de variabele, niet de waarde. Nu staat er eigenlijk 'read' zonder "
  "variabele, en belandt 'Jan' in $REPLY.", fout=3)

V(7, "Bash klaagt: [: missing `]'   Wat moet je aanpassen?", """
#!/bin/bash
a=5
if [ $a -lt 10]; then
  echo "kleiner dan 10"
fi
""", ["Een spatie tussen 10 en ]", "De ; voor then moet weg", "-lt moet < worden", "fi moet ] worden"],
  "Voor bash is 10] één woord. Rond [ en ] hoort ALTIJD een spatie: [ $a -lt 10 ]. "
  "[ is namelijk gewoon een commando, en ] zijn laatste argument.", fout=3)

V(7, "Je gebruikt > in plaats van -gt. Wat gebeurt er?", """
#!/bin/bash
a=5
if [ $a > 10 ]; then
  echo "groot"
else
  echo "klein"
fi
""", ["Het print groot en maakt een bestand 10", "Het print klein, zoals het hoort",
      "Een syntax error op regel 3", "Het print niets"],
  "> is een omleiding! De test wordt [ $a ] (niet leeg, dus waar) en je krijgt er gratis een "
  "leeg bestand met de naam 10 bij. Gebruik -gt voor getallen.", fout=3, tijd=40, finale=True)

V(7, "De gebruiker duwt gewoon op Enter. Bash: [: =: unary operator expected. Oplossing?", """
#!/bin/bash
read -p "Naam? " naam
if [ $naam = "jan" ]; then
  echo "Dag Jan!"
fi
""", ["Quotes zetten: \"$naam\"", "= vervangen door -eq", "read -n 1 gebruiken", "Het script met sudo starten"],
  "Een lege variabele verdwijnt gewoon, en dan staat er: [ = \"jan\" ]. Met quotes blijft er een "
  "lege tekst over: [ \"$naam\" = \"jan\" ]. Altijd quoten dus!", fout=3)

V(7, "line 6: syntax error: unexpected end of file   Wat ontbreekt er?", """
#!/bin/bash
if [ -e testfile.txt ]; then
  echo "bestaat al"
else
  touch testfile.txt
""", ["fi op het einde", "then na else", "} op het einde", "exit op het einde"],
  "Elke if sluit je af met fi (if achterstevoren). Zegt bash 'unexpected end of file', dan "
  "vergat je ergens iets te sluiten: fi, done, esac of een quote.", fout=5, tijd=25)

V(7, "Het rekenwonder uit labo 7. Wat drukt dit af?", """
#!/bin/bash
a=3
b=4
som=$a+$b
echo $som
""", ["3+4", "7", "34", "Een foutmelding"],
  "Voor bash is alles tekst, tot je om een berekening vraagt. Rekenen doe je tussen dubbele "
  "haakjes: som=$(($a + $b))", fout=4, tijd=20)

V(7, "Bash zegt: 3: command not found. Waar komt dat vandaan?", """
#!/bin/bash
a=3
b=4
som=$($a + $b)
echo "som: $som"
""", ["Enkele haakjes: $( ) voert een commando uit", "a en b moeten tussen quotes staan",
      "Er moet een ; achter regel 4", "bash kan niet verder tellen dan 2"],
  "$( ) is commando-substitutie: bash probeert het programma '3' te starten. Rekenen vraagt "
  "dubbele haakjes: $(( $a + $b ))", fout=4)

V(7, "Jan Peeters vult zijn naam in. Welk bestand wordt er aangemaakt?", """
#!/bin/bash
naam="Peeters"
voornaam="Jan"
touch $naam_$voornaam.txt
""", ["Jan.txt", "Peeters_Jan.txt", "Peeters_.txt", "$naam_$voornaam.txt"],
  "Een _ mag in een variabelenaam, dus bash zoekt $naam_ en die bestaat niet. Accolades tonen "
  "waar de naam stopt: ${naam}_$voornaam.txt", fout=4, tijd=40, finale=True)

V(7, "Iemand heeft een dubbele voornaam. Hoeveel bestanden maakt dit script?", """
#!/bin/bash
voornaam="Jan Peter"
touch $voornaam.txt
""", ["Twee: Jan en Peter.txt", "Eén: Jan Peter.txt", "Eén: JanPeter.txt", "Nul: een foutmelding"],
  "Zonder quotes knipt bash de waarde op elke spatie in stukken. "
  "touch \"$voornaam.txt\" maakt wel één bestand.", fout=3)

V(7, "In de tweede shell is de variabele leeg. Wat ontbreekt er?", """
$ var1="test"
$ bash
$ echo $var1

$
""", ["export var1 voor je bash start", "echo moet printenv zijn", "var1 moet in hoofdletters",
      "Er moet sudo voor bash"],
  "Een variabele leeft enkel in de huidige shell. Met export var1 geef je hem door aan alle "
  "child-processes, zoals een nieuwe shell of een script.", fout=1)

V(7, "line 7: syntax error: unexpected end of file   Wat is de beste oplossing?", """
#!/bin/bash
if [ $keuze -eq 1 ]; then
  touch $bestand
else if [ $keuze -eq 2 ]; then
  rm $bestand
fi
""", ["else if vervangen door elif", "fi vervangen door end if", "-eq vervangen door =",
      "then weglaten op regel 4"],
  "'else if' start een tweede, geneste if, en die wil dus ook een eigen fi. "
  "Met elif blijft het één if met één fi.", fout=4)

V(7, "syntax error near unexpected token `else'   Waar zit de fout?", """
#!/bin/bash
if [ -e testfile.txt ] then
  rm testfile.txt
else
  touch testfile.txt
fi
""", ["Regel 2: er ontbreekt een ; voor then", "Regel 3: rm moet met -f",
      "Regel 4: else moet met een ;", "Regel 2: -e moet -f zijn"],
  "then moet op een nieuwe regel staan, of na een puntkomma: if [ ... ]; then. Bash meldt de "
  "fout pas bij else, maar ze staat er twee regels boven.", fout=2)

V(7, "Je menu vraagt 1 of 2, maar de gebruiker tikt 'een'. Wat zie je?", """
#!/bin/bash
read -p "Kies 1 of 2: " keuze
if [ $keuze -eq 1 ]; then
  echo "bestand maken"
else
  echo "foute keuze"
fi
""", ["integer expression expected + foute keuze", "bestand maken", "Enkel: foute keuze",
      "Het script stopt meteen met een fout"],
  "-eq werkt enkel met getallen. De test mislukt met een foutmelding, en een mislukte test telt "
  "als 'niet waar': dus voert bash ook nog de else uit.", fout=3, tijd=35)

V(7, "Wat is het verschil tussen deze twee tests?", """
[ $a = 10 ]
[ $a -eq 10 ]
""", ["= vergelijkt tekst, -eq vergelijkt getallen", "Er is geen enkel verschil",
      "= is een toekenning en verandert a", "-eq werkt enkel met bestanden"],
  "Het verschil merk je bij 010: als getal is dat gelijk aan 10, als tekst niet. Vuistregel: "
  "= voor tekst, en -eq -ne -lt -le -gt -ge voor getallen.")

# ==========================================================================
#  LABO 8 - case, alias, parameters, tput, while, until
# ==========================================================================
V(8, "syntax error near unexpected token `)'   Wat ontbreekt er?", """
case $antwoord in
  start)
    echo "jouw keuze was start"
  stop)
    echo "jouw keuze was stop"
  ;;
esac
""", [";; na regel 3", "fi na regel 3", "break na regel 3", "do na regel 1"],
  "Elke keuze in een case eindigt met twee puntkomma's. Zonder ;; denkt bash dat stop) nog bij "
  "de code van start hoort. Geen break zoals in C#!", fout=3)

V(8, "Je tikt 'start' in. Wat antwoordt dit script?", """
read antwoord
case $antwoord in
  *)     echo "ken ik niet" ;;
  start) echo "we starten!" ;;
  stop)  echo "we stoppen!" ;;
esac
""", ["ken ik niet", "we starten!", "ken ik niet en dan we starten!", "Een syntax error"],
  "case neemt de EERSTE keuze die past, en * past altijd. Zet *) dus helemaal onderaan, "
  "als vangnet.", fout=3)

V(8, "De gebruiker tikt 5. Wat verschijnt er?", """
read cijfer
case $cijfer in
  1-8) echo "tussen 1 en 8" ;;
  *)   echo "iets anders" ;;
esac
""", ["iets anders", "tussen 1 en 8", "Allebei", "Een syntax error"],
  "Zonder vierkante haken is 1-8 letterlijk de tekst '1-8'. Een bereik schrijf je als [1-8]) "
  "en dat past op precies één teken.", fout=3)

V(8, "Waarmee sluit je een case af?", "",
  ["esac", "end case", "done", "fi"],
  "case achterstevoren is esac, net zoals if eindigt met fi. Maar een lus eindigt met done. "
  "(Gelukkig maar: 'elihw' krijgt niemand getypt.)", tijd=15)

V(8, "De terminal blijft maar nullen spuwen! Wat is er vergeten?", """
#!/bin/bash
getal=0
while [ $getal -lt 10 ]
do
  echo $getal
done
""", ["getal=$(($getal+1)) in de lus", "break na done", "fi voor done", "read getal voor de lus"],
  "getal blijft eeuwig 0, dus de voorwaarde blijft eeuwig waar. Zorg dat er IN de lus iets "
  "verandert. Zit je al vast? Ctrl+C redt je.", fout=5)

V(8, "Iemand maakte van while gewoon until. Wat drukt dit af?", """
getal=0
until [ $getal -lt 10 ]
do
  echo $getal
  getal=$(($getal+1))
done
echo "klaar"
""", ["Enkel: klaar", "0 tot 9 en dan klaar", "0 tot 10 en dan klaar", "Een oneindige reeks"],
  "until loopt TOT de voorwaarde waar is, en 0 is al meteen kleiner dan 10. Wissel je while om "
  "naar until, draai dan ook de test om: -lt wordt -ge.", fout=2)

V(8, "Wat is het LAATSTE getal dat op het scherm komt?", """
getal=0
while [ $getal -lt 10 ]
do
  echo $getal
  getal=$(($getal+1))
done
""", ["9", "10", "11", "0"],
  "Bij 10 is '10 -lt 10' niet meer waar, dus 9 is het laatste. Wil je 10 erbij, "
  "gebruik dan -le.", tijd=20)

V(8, "Raad het getal: [: -ne: unary operator expected. Wat ging er mis?", """
#!/bin/bash
getal=37
while [ $raad -ne $getal ]
do
  read -p "Raad het getal: " raad
done
echo "Goed geraden!"
""", ["raad is nog leeg bij de eerste test", "-ne bestaat niet, het is -neq", "37 moet tussen quotes staan",
      "read mag niet in een lus staan"],
  "De lus test $raad voor er ooit iets gevraagd is. De test mislukt, de lus start niet en je hebt "
  "meteen 'goed geraden'. Zet eerst raad=0 of een read ervoor.", fout=3, tijd=35, finale=True)

V(8, "Na color.sh blijft je hele terminal rood. Wat ontbreekt op het einde?", """
#!/bin/bash
tput setaf 1
echo "$2"
""", ["tput sgr0", "tput setaf 0", "clear", "tput reset color"],
  "setaf blijft gelden tot je het terugzet. tput sgr0 herstelt alle instellingen. Met setaf 0 "
  "krijg je zwarte tekst... op een zwarte achtergrond. Succes!", fout=3)

V(8, "color.sh doet echo $2. Wat verschijnt er in het rood?", """
$ ./color.sh red hallo allemaal daar
""", ["hallo", "hallo allemaal daar", "red hallo", "daar"],
  "Elke spatie start een nieuwe parameter: $1=red, $2=hallo, $3=allemaal... Zet quotes rond de "
  "zin: ./color.sh red \"hallo allemaal daar\"", fout=1)

V(8, "Je wil parameter 10 afdrukken. $1 bevat 'red'. Wat toont echo $10?", """
#!/bin/bash
echo $10
""", ["red0", "De tiende parameter", "Een lege regel", "10"],
  "Bash leest $10 als $1 gevolgd door een 0. Vanaf 10 heb je accolades nodig: ${10}", fout=2)

V(8, "bash: alias: cls: not found   Wat is er mis?", """
$ alias cls = "clear; ls"
""", ["De spaties rond de =", "De ; mag niet in een alias", "cls bestaat al in Linux", "Er moet sudo voor"],
  "Zelfde regel als bij variabelen: geen spaties rond =. "
  "Correct: alias cls=\"clear; ls\"", fout=1, tijd=20)

V(8, "Deze regel kopieerde je uit een pdf. Waarom ontploft hij?", """
$ naam=“Tux Pinguin”
bash: Pinguin”: command not found
""", ["Krulquotes “ ” zijn geen echte quotes", "Pinguin is een gereserveerd woord",
      "Een naam mag geen spatie bevatten", "Er moet een $ voor naam"],
  "Pdf's en Word maken van \" vaak mooie krulletjes. Voor bash zijn dat gewone letters, dus de "
  "spatie knipt de tekst door. Typ quotes altijd zelf!", fout=1, finale=True)

V(8, "Wat drukt deze teller af?", """
getal=0
while [ $getal -lt 3 ]
do
  echo $getal
  getal=$getal+1
done
""", ["0 en dan een foutmelding", "0, 1 en 2", "1, 2 en 3", "Oneindig veel nullen"],
  "Na de eerste ronde bevat getal de TEKST '0+1'. Daar kan -lt niet mee om: 'integer expression "
  "expected'. Het moet getal=$(($getal+1)) zijn.", fout=5, tijd=35)

# ==========================================================================
#  LABO 9 - for, lijsten, break/continue, functies, 2>
# ==========================================================================
V(9, "Wat drukt deze lus af?", """
lijst="een twee drie"
for item in lijst
do
  echo $item
done
""", ["lijst", "een, twee en drie onder elkaar", "een twee drie op één regel", "Niets"],
  "Zonder $ is lijst gewoon een woord, dus de lus loopt één keer met item=lijst. "
  "Het moet zijn: for item in $lijst", fout=2)

V(9, "Hier staan er wel quotes rond $lijst. Hoe vaak loopt de lus?", """
lijst="een twee drie"
for item in "$lijst"
do
  echo $item
done
""", ["1 keer", "3 keer", "0 keer", "13 keer, één per teken"],
  "Quotes houden de tekst samen als één geheel. Meestal wil je dat, maar hier wil je net dat bash "
  "op de spaties knipt: for item in $lijst", fout=2)

V(9, "bash: `$i': not a valid identifier   Waar zit de fout?", """
for $i in {1..5}
do
  echo $i
done
""", ["Regel 1: i moet hier zonder $", "Regel 1: {1..5} moet (1..5) zijn", "Regel 3: i moet hier zonder $",
      "Regel 2: do moet { zijn"],
  "for kent een waarde TOE aan i, en toekennen doe je zonder $. Pas bij het gebruik in de lus "
  "schrijf je $i.", fout=1, rij=False)

V(9, "De gebruiker wil tot 5 tellen. Wat verschijnt er?", """
n=5
for i in {1..$n}
do
  echo $i
done
""", ["{1..5}", "1 2 3 4 5 onder elkaar", "1 en 5", "Een syntax error"],
  "Bash werkt de accolades uit VOOR het de variabelen invult, en met $n lukt dat niet. "
  "Gebruik for i in $(seq 1 $n), of een while-lus.", fout=2, tijd=35, finale=True)

V(9, "Je wil de uitvoer van ls bewaren in een variabele. Wat drukt dit af?", """
inhoud=ls
echo $inhoud
""", ["ls", "De bestanden in deze map", "Een lege regel", "ls: command not found"],
  "Dit bewaart enkel de letters 'ls'. Om een commando uit te voeren en het RESULTAAT te bewaren, "
  "heb je commando-substitutie nodig: inhoud=$(ls)", fout=1)

V(9, "Je gebruikt exit om uit de lus te springen. Wat zie je bij antwoord n?", """
for bestand in $(ls)
do
  read -p "verder gaan j/n? " antw
  if [ "$antw" = "n" ]; then
    exit
  fi
done
echo "Alles verwerkt"
""", ["Niets meer: het hele script stopt", "Alles verwerkt", "De vraag bij het volgende bestand",
      "Een syntax error"],
  "exit stopt het hele SCRIPT, break stopt enkel de LUS. Met break gaat het script verder na "
  "done en krijg je je eindmelding wel.", fout=5)

V(9, "Break of continue? Welke getallen verschijnen er?", """
for n in {1..5}
do
  if [ $n = 3 ]; then
    continue
  fi
  echo $n
done
""", ["1 2 4 5", "1 2", "1 2 3 4 5", "3"],
  "continue slaat enkel de rest van DEZE ronde over, dus alleen 3 ontbreekt. Met break zou de "
  "lus helemaal stoppen en kreeg je enkel 1 2.", tijd=25)

V(9, "bash: begroet: command not found   Maar de functie staat er toch?!", """
#!/bin/bash
begroet

function begroet {
  echo "Hallo!"
}
""", ["De functie moet boven de oproep staan", "De oproep moet begroet() zijn",
      "function moet met een hoofdletter", "De functie moet in een apart bestand"],
  "Bash leest van boven naar onder. Op regel 2 bestaat de functie nog niet. "
  "Zet functies dus bovenaan in je script.", fout=2)

V(9, "De functie opnieuw is correct gemaakt. Hoe roep je ze op?", "",
  ["opnieuw", "opnieuw();", "call opnieuw", "function opnieuw"],
  "Een functie gebruik je zoals elk ander commando: gewoon de naam. Haakjes zoals in C# geven "
  "een syntax error. Parameters volgen na een spatie: opnieuw jan", tijd=20)

V(9, "De map bestaat niet. Waar belandt de foutmelding?", """
$ cd bestaatniet > error.txt
""", ["Op het scherm, en error.txt is leeg", "In error.txt", "Op het scherm en in error.txt",
      "Nergens, ze verdwijnt"],
  "> vangt enkel gewone output. Foutmeldingen nemen een andere uitgang, nummer 2: "
  "cd bestaatniet 2> error.txt", fout=1)

V(9, "Je wil de fout opvangen, maar ze blijft op het scherm. Waarom?", """
$ ls geheim 2 > error.txt
ls: cannot access 'geheim': No such file ...
ls: cannot access '2': No such file ...
""", ["Er mag geen spatie tussen 2 en >", "2 moet 1 zijn", "error.txt bestaat nog niet",
      "ls kan geen fouten geven"],
  "Met een spatie is 2 gewoon een extra argument voor ls, en vangt > enkel de normale output. "
  "Schrijf 2> altijd aan elkaar.", fout=1)

V(9, "In de map staat één bestand: mijn foto.jpg. Hoe vaak vraagt het script iets?", """
for bestand in $(ls)
do
  read -p "$bestand kopiëren j/n? " antw
done
""", ["2 keer: voor mijn en voor foto.jpg", "1 keer: voor mijn foto.jpg", "0 keer", "Oneindig vaak"],
  "De lijst wordt geknipt op elke spatie. Veiliger is for bestand in * : dan blijft elke "
  "bestandsnaam heel. Zet daarna ook quotes rond \"$bestand\".", fout=1)

V(9, "De map fotos bevat a.jpg en b.jpg. Wat zit er na afloop in fotos?", """
mkdir kopiedir
cd fotos
for f in $(ls)
do
  cp $f kopiedir
done
""", ["a.jpg, b.jpg en een BESTAND kopiedir", "a.jpg, b.jpg en een map vol kopies",
      "Enkel a.jpg en b.jpg", "Niets, cp verplaatst de bestanden"],
  "Na cd fotos bestaat er hier geen map kopiedir, dus cp maakt er een BESTAND van en overschrijft "
  "het telkens. Het juiste pad is ../kopiedir/", fout=5, tijd=45, finale=True)

V(9, "[1: command not found   Hoe repareer je deze eindeloze lus?", """
while [1 = 1]
do
  echo "Blijven gaan!"
done
""", ["Spaties na [ en voor ]", "1 = 1 moet 1 == 1 zijn", "while moet until zijn", "1 moet tussen quotes staan"],
  "Zonder spatie zoekt bash een programma met de naam '[1'. Na [ en voor ] hoort altijd een "
  "spatie, ook bij while en until.", fout=1, tijd=20)

V(9, "syntax error near unexpected token `echo'   Wat ontbreekt er?", """
for getal in {1..20}
  echo $getal
done
""", ["do na regel 1", "then na regel 1", "{ na regel 1", "fi na regel 2"],
  "for ... in ... do ... done: do opent en done sluit. Bij if hoort then, bij lussen hoort do.",
  fout=1, tijd=20)

V(9, "Je script uit labo 9 geeft dit. Wat is de oorzaak?", """
$ ./eigenaar.sh
chown: changing ownership of 'test.txt':
Operation not permitted
""", ["Enkel root mag de eigenaar wijzigen: sudo", "Het bestand bestaat niet", "De groep bestaat niet",
      "Het script mist uitvoerrechten"],
  "Een gewone gebruiker mag geen bestanden weggeven. Start het script met sudo. Een onbekende "
  "user geeft een andere melding: 'invalid user'. Lees dus wat er staat!", fout=2)

V(9, "De gebruiker tikt een hoofdletter J. Wat gebeurt er?", """
read -n 1 -p "kopiëren j/n? " antw
if [ "$antw" = "j" ]; then
  cp "$f" ../kopiedir/
fi
""", ["Er wordt niets gekopieerd", "Het bestand wordt gekopieerd", "Een syntax error",
      "read weigert de hoofdletter"],
  "Linux maakt altijd onderscheid tussen hoofdletters en kleine letters. Vang beide op, "
  "bijvoorbeeld met case $antw in [jJ]) ...", fout=2, tijd=25)

V(9, "Je pakt je scripts in voor Digitap. Wat gebeurt er met a.sh?", """
$ ls
a.sh  b.sh
$ tar -czf *.sh labo9.tar.gz
""", ["a.sh wordt overschreven door het archief", "a.sh zit netjes in labo9.tar.gz",
      "a.sh wordt uitgevoerd", "Niets, tar vraagt eerst bevestiging"],
  "Na -f komt de naam van het ARCHIEF. Hier is dat a.sh... en weg is je werk. Eerst het archief, "
  "dan de bestanden: tar -czf labo9.tar.gz *.sh", fout=3, tijd=40, finale=True)
