# A többi írott rész: borító, borderou, tema, átadási jegyzőkönyv

Az iroda négy projektjéből és két kész archív anyagból (2026). Az építész még nem nézte át.

## COPERTA (borító)

Az iroda fejléce, nagy betűs cím (MEMORIU, BORDEROU vagy a teljes dokumentáció neve), majd: Faza, Denumirea proiectului, Amplasament, Beneficiar **a lakcímével**, Proiectant general, Nr. proiect, Data.

Az **Amplasament** az építés helye, a beneficiar címe a lakóhelye. A kettő könnyen összecserélődik: egy projektben a tervlapok egy részén a megrendelő lakcíme állt a telek címe helyén. Mindkettőt a CF-fel vesd össze.

## BORDEROU (rajzjegyzék)

1. **PIESE SCRISE**: borító, borderou, memoriu, mellékletek.
2. **PIESE DESENATE**, két részben: RELEVEU, majd PROPUNERE. Egy sor: `A-nn`, cím, lépték.
3. Hely, dátum, aláírás helye.

Szabályok:

- A borderou a **kész PDF-lapokból** készül, nem egy korábbi listából. Két mintában a léptékek már nem egyeztek a lapokkal.
- Fotónak, látványtervnek és nyílászáró-táblának nincs léptéke: „-".
- Üres lap nem kerül bele. Hiányzó sorszámot magyarázz meg vagy számozz újra.
- A lista a pecsét címét használja, nem a fájl nevét.
- Ellenőrzés: `sheet_text_check.py <PDF-mappa> --borderou <borderou PDF>`.

Ha az építész kéri, írj tervezetet a lapokból. A hiányzó, de a projekt címéből vagy a törvényből következő lapokat külön listában add meg, ne a borderouban.

## TEMA DE PROIECTARE

A tervezési szerződés 1. melléklete. Mezői: megrendelő, hely, tulajdon, CF, CU, PUZ vagy PUG, műemléki helyzet, a meglévő épület leírása, közművek, kért munkák, jogszabályok. A memoriu 1.4 és 1.5 fejezetének jó forrása, de **a szándékot írja le, nem a tervet**: ha a rajz mást mutat, a rajz az új, és a különbség kérdés. A régi mintában még a 50/1991-es és a 10/1995-ös törvény áll: most 169/2026.

## PROCES VERBAL DE PREDARE-PRIMIRE

Iktatószám, projektszám, megrendelő, tervező, szerződés száma, a dokumentáció címe és fázisa, „Documentația conform Borderou anexat", hely, dátum, két aláírás. A fázis legyen ugyanaz, mint a borítón és a lapokon.

## Mi legyen egyforma mindenhol

Projekt címe, fázis, projektszám, telekcím, kataszteri szám, megrendelő neve: borító = borderou = memoriu = minden pecsét = CU.
