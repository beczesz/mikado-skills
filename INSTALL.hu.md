# Telepítés

A skill a te gépeden fut. A megnyitott Archicad-projektet csak olvassa, nem módosítja.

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

## Jó tudni

- A Claude a kiolvasott projektadatokat feldolgozza, ezért azok eljutnak az AI-szolgáltatóhoz. Ügyfél projektjénél ezt vedd figyelembe.
- Ez a repó nyilvános. Tervet, jelentést, képet vagy ügyféladatot ne tölts fel ide.
- A szabályok egyetlen projekt alapján készültek. Ha valamit másképp csinálsz, mondd el a Claude-nak, és javítsátok a skillben.
- A felhőben futó munkamenet nem éri el az Archicadet, ezért helyi munkamenet kell.
