---
name: mikado-permit-reader
description: "Hatósági iratok olvasása: urbanisztikai bizonylat (certificat de urbanism), aviz, OAR igazolás, telekkönyv, szkennelt PDF is. Kiírja a számot, a dátumot, a lejáratot, a kért avizeket, a szabályozási korlátokat és a feltételeket, és összeveti az iratokat egymással. Akkor használd, amikor valaki ilyet kér: olvasd el a bizonylatot, mit kér a CU, mikor jár le az aviz, mi hiányzik az engedélyhez, nézd át az avizeket."
---

# Mikado iratolvasó

Elolvassa egy projekt hatósági iratait, és egy-egy rövid rekordba írja, ami bennük van. Csak olvas.

Állapot: v0.1.0. 79 valódi iraton készült, köztük öt engedélykérelmen (8 projekt, 2024-2026). Az építész még nem nézte át.

## Alapszabályok

1. Csak azt írd le, ami az iraton áll. Ami üres vagy olvashatatlan, az `unsure`, magyarázattal. Ne találd ki.
2. A `CI` mappát és minden személyi iratot hagyj ki. A programok a nevük alapján kihagyják, de a nevük lehet más is.
3. A rekordba nem kerül személyi szám, bankszámlaszám, telefonszám. Az ellenőrző program hibát jelez rájuk.
4. A rekord ügyféladat: a projekt mellé vagy a dashboard adatmappájába kerül, ebbe a repóba soha.
5. Hogy mi felel meg a jogszabálynak, azt az építész és a hatóság dönti el.

## Lépések

1. **Lapok.** `python3 prepare_pages.py KIMENET --ocr FÁJL.pdf ...` A szöveges lapból szöveg lesz, a szkenneltből kép és egy gépi olvasat (OCR). Poppler kell hozzá, az OCR-hez tesseract.
2. **Olvasás.** A szkennelt lapot képként olvasd el, minden oldalt. Az első olvasat a tiéd, az OCR csak a második.
3. **Rekord.** Aktusonként egy JSON: [record-format.md](record-format.md). Egy PDF-ben két aktus is lehet. Az engedélykérelem űrlapja is kap rekordot (`application`), és a még megválaszolatlan kérelem is (`request`): így látszik, mi van úton.
4. **Ellenőrzés.** `python3 check_record.py REKORD.json ... --pages KIMENET --project` Minden `LOOK` sornál nézd meg újra a lapot nagyítva (300 dpi). Minden `FOUND` sor kérdés vagy teendő.
5. **Jelentés** magyarul: elöl a lejárt és a hiányzó irat, utána az eltérések az irat nevével, végül a feltételek, amelyek a tervre vagy a kivitelezésre hatnak.

## Mire figyelj

**A szám és a dátum**

- A bizonylaton két szám van: az iktatószám (fent) és a bizonylat száma (a cím alatt). Az avizek a másodikat idézik.
- Székelyudvarhelyen a bizonylat számát és dátumát kézzel írják be. A kézírást és a kopott számjegyet nagyítsd ki, és mindig igazold egy másik irattal vagy ugyanannak az iratnak egy másik helyével. Az OCR ugyanazt a számjegyet ugyanúgy félreolvashatja, mint te. A legjobb az OAR igazolás és a kulturális aviz, mert gépelve idézik a számot és a dátumot.
- Az idézet is lehet hibás. Ha az OAR igazolás más számot ír, az kérdés az építésznek, mert az igazolás a beadandó csomag része.
- A kérelem dátuma, a kiadás, az átadás és a befizetés dátuma négy külön dátum. A lejárat a kiadástól számít.

- A telekkönyvi szám menet közben változhat: az új kivonat megnevezi a régit. Ilyenkor az avizek még a régit idézik, ez nem hiba, de a kérelembe az új kell.
- Ha két irat más házszámot vagy telekkönyvi számot ír, a friss telekkönyvi kivonat a mérvadó. Írd le, melyik irat tér el, és kérdezz.
- Más ügyfél adata is bent maradhat egy sablonból készült iratban. Név, cím, projektszám és szerződésszám minden iraton ezé a projekté legyen.
- Az engedélykérelem űrlapján a legtöbb az elírás. Mire figyelj, és mennyi ideig tartanak az avizek: [timeline.md](timeline.md).

**A lejárat**

- Láttunk 6, 12 és 24 hónapot. Soha ne feltételezz 24-et.
- Ha az érvényesség helye üres, keress javított példányt a mappában. Volt ilyen: a hivatal kézzel pótolta és lepecsételte.
- A bizonylat előbb is megszűnhet, például egy új zónaterv elfogadásakor. Ez az 1. pontban áll.
- A hosszabbítás a 4. oldalon van. Ha üres, nincs hosszabbítás.
- Az avizek egy része hamarabb lejár, mint a bizonylat. A vízmű avize 12 hónapos is lehet, egy alkalmi útkezelői hozzájárulás pedig csak néhány hét.

**Mit kér a bizonylat**

- Csak a bejelölt négyzet számít, a felsorolás nem. A négyzetet képen nézd: a szövegrétegben gyakran elvész.
- Több kérésnek nincs négyzete, mégis kell: környezetvédelmi irat, OAR igazolás, befizetések, nyilatkozat a perről.
- Az új űrlap (F_CU_07, 169/2026-os törvény) 7. pontja mondja meg, kell-e PUD vagy PUZ. Ha egyik sincs bejelölve, kérdezz rá.
- A tervellenőrt az új űrlapon a 10. pont kérheti.

**A korlátok**

- A szintszámok listáját szó szerint írd le. A „max. P+2” és a „P, P+M, P+E” nem ugyanaz.
- A csatolt szabályzat-kivonat egy másik zóna végével is kezdődhet. A POT és a CUT a bizonylat 3. (új űrlapon 6.) pontjából jön, nem a mellékletből.
- Írd ki a tilalmakat is (anyag, szín, tető, nyílászáró), mert a memoriut és a homlokzatot ezekhez kell mérni.

**Mi számít aviznak**

| Irat | Mit jelent |
|---|---|
| „Clasarea notificării” (környezetvédelem) | lezárva, nem kell külön engedély: megvan |
| „Notificare” (DSP) | ez a közegészségügyi válasz: megvan |
| Útkezelő levele: „nu se impune emiterea acordului” | nem kell, de a szövegben lehet feltétel |
| „Acord prealabil” és „autorizație de amplasare și acces” | két külön aktus, a másodikat az építési engedély előtt kérik |
| Áram: „aviz de amplasament” | nem csatlakozási engedély (ATR), azt külön kell kérni |
| ISU „acord pentru comercializarea articolelor pirotehnice” | árusítási engedély, nem az épület tűzvédelmi avize |
| Átvételi lap, befizetési bizonylat, aláírt kérelem | nem aviz, akkor sem, ha a fájl neve az. Mindig a tartalmát nézd |

## Mennyire megbízható

- 79 iratban 269 nyomtatott értékből 265-öt a második olvasat is megtalált. A többi négy dátum: az irat hónapként, rövidítve vagy egyáltalán nem írja ki. További 43 érték kézírás, ezeket külön kell megnézni.
- Egy-egy elrontott számjegyből az ellenőrzés 728 esetből 655-öt vett észre (90%). A rövid számokat (házszám, POT, hónap) gyakran nem: ezeket a lapon nézd meg kétszer.
- Az ellenőrzés egy olyan dátumot is kiszűrt, amelyet a Claude találgatásból írt be. Egy félreolvasott iktatószámot viszont nem, mert az OCR ugyanúgy tévedett.
- A mércét és a rekordokat ugyanaz a Claude olvasta, ezért ez nem független próba. Az lesz az, ha az építész húsz iratot átnéz.
