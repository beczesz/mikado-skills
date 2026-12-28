# Telepítés

Ezek a skillek vannak itt:

- **mikado-model-check**: a megnyitott Archicad-projektet nézi át. Csak olvassa, nem módosítja. Az 1–3. pont erről szól.
- **mikado-memoriu**: román nyelvű memoriut ír a tervlapokból. Ehhez nem kell Archicad, lásd a 4. pontot.
- **mikado-area-calc**: kiszámolja a beépített, a szint- és a hasznos területeket a memoriuhoz. Lásd az 5. pontot.
- **mikado-render**: fotószerű külső látványképet készít a modellből. Lásd a 6. pontot.
- **mikado-sketch-to-plan**: a kézi felmérési skiccből méretarányos alaprajzot rajzol, és megnézi, kijönnek-e a méretek. Lásd a 7. pontot.
- **mikado-permit-reader**: elolvassa a hatósági iratokat, a szkennelteket is, és összeveti őket. Lásd a 9. pontot.

## 1. Ami kell hozzá

1. **Archicad.** A skillt az angol (INT) Archicad 30-cal próbáltuk ki.
2. **Tapir bővítmény** az Archicadhez, a saját kiadási oldaláról: [Tapir 3.1.0](https://github.com/ENZYME-APD/tapir-archicad-automation/releases/tag/3.1.0). Archicad 30-hoz Macen a `TapirAddOn_AC30_Mac.zip`, Windowson a `TapirAddOn_AC30_Win.apx` kell. Az Archicadben az *Options > Add-On Manager* ablakban add hozzá.
3. **Python 3.9 vagy újabb.** Ha nincs a gépen: [python.org/downloads](https://www.python.org/downloads/).
4. **Claude Code**, például a Claude asztali alkalmazás Code füle.

## 2. A skill telepítése

**A legegyszerűbb út:** nyiss egy helyi munkamenetet a Claude Code-ban, és írd be ezt:

> Telepítsd a https://github.com/beczesz/mikado-skills repóból a mikado-model-check skillt a saját skillmappámba (~/.claude/skills), és futtasd le a tesztjeit.

**Kézzel:**

1. A repó oldalán: *Code > Download ZIP*, majd csomagold ki.
2. Másold a `skills/mikado-model-check` mappát ide:
   - Mac: `~/.claude/skills/`
   - Windows: a felhasználói mappádban a `.claude\skills\` mappába
3. A végén a `SKILL.md` itt legyen: `~/.claude/skills/mikado-model-check/SKILL.md`.
4. Ha a `/mikado-model-check` nem jelenik meg, indíts új munkamenetet.

## 3. Használat

1. Nyisd meg a projekt **másolatát** az Archicadben. Az eredetit tartsd egy `original` nevű mappában: onnan a program nem olvas.
2. Legyen elöl az alaprajz, és ne legyen nyitva párbeszédablak.
3. Írd be a Claude Code-ban: `/mikado-model-check`, vagy csak ennyit: „Nézd át a tervet.”

A jelentés a te gépeden készül el, magyarul. A lista eltéréseket mutat, nem mondja ki, hogy a terv megfelel.

## 4. Memoriu írása (mikado-memoriu)

Csak Claude Code kell hozzá, Archicad, Tapir és Python nem.

**Telepítés:** nyiss egy helyi munkamenetet a Claude Code-ban, és írd be ezt:

> Telepítsd a https://github.com/beczesz/mikado-skills repóból a mikado-memoriu skillt a saját skillmappámba (~/.claude/skills).

Kézzel ugyanúgy megy, mint a 2. pontban, csak a `skills/mikado-memoriu` mappát másold.

**Használat:** add meg a tervcsomag PDF-jét és a meglévő iratokat (certificat de urbanism, extras CF, szakvélemények), majd írd be: `/mikado-memoriu`, vagy ennyit: „Írj memoriut ehhez a tervhez.”

Egy szerkeszthető román szöveget és egy külön kérdéslistát kapsz. Ami hiányzik, ott `[DE COMPLETAT]` áll, ami ellentmondásos, ott `[DE VERIFICAT]`. Beadás előtt az építésznek át kell néznie, és a jogszabályok hatályát ellenőrizni kell.

## 5. Területszámítás (mikado-area-calc)

Kell hozzá az Archicad, a Tapir és a Python az 1. pont szerint, és három Python-csomag. Ezeket a Claude felteszi, ha igent mondasz rá.

**Telepítés:** nyiss egy helyi munkamenetet a Claude Code-ban, és írd be ezt:

> Telepítsd a https://github.com/beczesz/mikado-skills repóból a mikado-area-calc skillt a saját skillmappámba (~/.claude/skills), tedd fel a szükséges Python-csomagokat egy külön környezetbe, és futtasd le a tesztjeit.

**Használat:**

1. Nyisd meg a projekt **másolatát** az Archicadben, elöl az alaprajzzal.
2. Írd be: `/mikado-area-calc`, vagy ennyit: „Számold ki a területeket a memoriuhoz.”
3. Az IFC-exportnál a **General Parametric Export** fordító kell. Az „Exact Geometry Export” a próbánkon a falak felét figyelmeztetés nélkül kihagyta.

Egy román táblázatot kapsz, amelyet a memoriuba át lehet venni, és egy listát az eltérésekről. A program kétszer mér: egyszer az Archicad falaiból, egyszer az IFC-ből. Ez a számolást igazolja, a modell helyességét nem. Ami a modellben nincs meg, ott `[DE COMPLETAT]` áll.

## 6. Látványterv (mikado-render)

Kell hozzá:

- **Blender 5**, ingyenes: [blender.org/download](https://www.blender.org/download/).
- **Python** az 1. pont szerint, és két Python-csomag.
- Kb. 380 MB fotózott anyag és növény a [Poly Havenről](https://polyhaven.com/license). Ingyenes, ügyfélmunkához is használható.
- Az exporthoz az **Archicad**. Ha már van IFC-fájlod, az is elég.

A Claude minden letöltés előtt megkérdez.

**Telepítés:** nyiss egy helyi munkamenetet a Claude Code-ban, és írd be ezt:

> Telepítsd a https://github.com/beczesz/mikado-skills repóból a mikado-render skillt a saját skillmappámba (~/.claude/skills), tedd fel a szükséges Python-csomagokat egy külön környezetbe, és futtasd le a tesztjeit.

**Kipróbálás projekt nélkül:** írd be ezt: „Készíts próbaképet a mikado-render mintaházáról.” Így kiderül, hogy a gépeden minden működik.

**Használat:**

1. Nyisd meg a projekt **másolatát** az Archicadben.
2. Írd be: `/mikado-render`, vagy ennyit: „Csinálj látványtervet a házról a kert felől.”
3. Az IFC-exportnál a **General Parametric Export** fordító kell. A többi fordító falakat hagyhat ki figyelmeztetés nélkül. A program ezért összeveti a falak, ablakok és ajtók számát az Archicaddel, és eltérésnél megáll.

**Ezeket készítsd elő:** a cserép típusa és színe, a vakolat, a lábazat, a fa és az ablakok színe, 3–4 helyszíni fotó, és hogy melyik nézet fontos.

A ház formája a modellből jön. A színek, a növények és a környezet feltételezés, amíg meg nem erősíted őket. Belső térhez és animációhoz ez a skill nem való.

## 7. Kézi skiccből alaprajz (mikado-sketch-to-plan)

Claude Code és Python kell hozzá az 1. pont szerint. Archicad és Tapir nem.

**Telepítés:** nyiss egy helyi munkamenetet a Claude Code-ban, és írd be ezt:

> Telepítsd a https://github.com/beczesz/mikado-skills repóból a mikado-sketch-to-plan skillt a saját skillmappámba (~/.claude/skills), és futtasd le a tesztjeit.

**Használat:** add meg a beszkennelt skiccet (PDF vagy kép), és írd be: `/mikado-sketch-to-plan`, vagy ennyit: „Rajzold fel a házat a skiccből, és nézd meg, kijönnek-e a méretek.” Ha már van kész terv, azt is add meg: a program egymásra rajzolja a kettőt.

Egy képet, egy DXF-fájlt és egy kérdéslistát kapsz. A bizonytalan szám piros. A rajz vázlat az ellenőrzéshez, a felmérést nem helyettesíti. Ferde falat, homlokzatot és tetőt még nem rajzol.

## 8. Projektek követése (dashboard)

Ez nem skill, hanem egy kis program: a böngészőben mutatja az összes projektet, hogy melyik hol tart, mire vár, és melyik irat hiányzik vagy járt le. Csak [Node.js 20 vagy újabb](https://nodejs.org/) kell hozzá, Archicad nem.

**Kipróbálás kitalált mintaprojektekkel:** a repó `dashboard` mappájában

```bash
npm run sample
```

Megnyílik a <http://localhost:4321> oldal. A mintában tett módosítások a program leállításakor eltűnnek.

**Saját projektekkel:** a projektek adatai egy külön mappában legyenek, **ne ebben a repóban**, mert ez nyilvános. A mappa felépítése a [dashboard/README.md](dashboard/README.md) fájlban van; a legegyszerűbb, ha a Claude-ot kéred meg, hogy hozza létre. Utána írd az útvonalát a `dashboard/local.json` fájlba (ez a fájl nem kerül fel a repóba):

```json
{ "data": "~/Mikado/dashboard-data" }
```

Ezután `npm start`, vagy Macen dupla kattintás a `start.command` fájlra. Az oldalon tett módosítás rögtön a mappába kerül, és ha a Claude ír a mappába, az oldal magától frissül. Az oldal csak ezen a gépen nyílik meg, telefonról nem.

**Mit tudsz rajta:** új projektet, teendőt, iratot és határidőt felvenni, átírni és törölni; a naplóba beírni, mi ment ki és mi jött be; egy helyen látni minden avizt, és hogy hány napja vártok rá. Ami szaggatott keretben van, azt a Claude csak feltételezi: egy kattintással megerősítheted. A program naponta másolatot tesz az adatokról az adatmappa `backups` részébe.

## 9. Hatósági iratok olvasása (mikado-permit-reader)

Claude Code és Python kell hozzá az 1. pont szerint, és a Poppler (Macen: `brew install poppler`). Szkennelt irathoz a Tesseract is (`brew install tesseract tesseract-lang`). Archicad nem kell.

**Telepítés:** nyiss egy helyi munkamenetet a Claude Code-ban, és írd be ezt:

> Telepítsd a https://github.com/beczesz/mikado-skills repóból a mikado-permit-reader skillt a saját skillmappámba (~/.claude/skills), és futtasd le a tesztjeit.

**Használat:** add meg a projekt irat-mappáját, és írd be: „Nézd át az avizeket, és mondd meg, mi hiányzik vagy mi járt le.” Az engedélykérelem űrlapját is add mellé beadás előtt: a program jelzi, ha más OAR-szám, projektszám vagy házszám áll rajta, mint az iratokon.

A személyi igazolványok mappáját ne add meg. Az eredmény ügyféladat, ezért a projekt mellett maradjon.

## Jó tudni

- A Claude a kiolvasott projektadatokat feldolgozza, ezért azok eljutnak az AI-szolgáltatóhoz. Ügyfél projektjénél ezt vedd figyelembe.
- Ez a repó nyilvános. Tervet, jelentést, képet vagy ügyféladatot ne tölts fel ide.
- A szabályok egyetlen projekt alapján készültek. Ha valamit másképp csinálsz, mondd el a Claude-nak, és javítsátok a skillben.
- A felhőben futó munkamenet nem éri el az Archicadet, ezért helyi munkamenet kell.
