# Egy projekt menete és átfutási ideje

Három lezárt projektet követtünk végig a mappájukból (2024-2025), öt másiknak csak az iratait olvastuk. Kevés adat: tervezéshez támpont, ígérni nem lehet belőle.

## A sorrend, ahogy a mappákban látszik

1. Bizonylat kérése (CU), mindhárom projektben még a szerződés előtt
2. Tema és szerződés, közben talajvizsgálat és geodéziai felmérés. Meglévő háznál fotók és felmérési lapok
3. Első vázlatok és látványképek. Mindhárom projektben volt elvetett vagy átrajzolt változat
4. OAR bejegyzés és az avizek kérése
5. Rajz a statikusnak és a gépésznek
6. Teljes lapsor, memoriu, költségbecslés, átadási jegyzőkönyv
7. Módosítás az avizek vagy a megrendelő miatt, új lapok
8. Tervellenőr, aláírt engedélykérelem

Védett környezetben (egy projekt) a kulturális aviz megelőzi a javaslat végleges lapjait, mert az mondja meg, mi változhat.

## Mért idők

| Mi | Nap |
|---|---|
| CU: iktatástól a kiadásig (7 projekt) | 0, 1, 5, 7, 24, 30, 39 |
| Vízmű avize: aláírt kérelemtől | 18, 22 |
| Áramszolgáltató: iktatástól a válaszig | 15, 15 |
| Áramszolgáltató: aláírt űrlaptól az iktatásig | 4, 74 |
| Közegészségügy (DSP): aláírt kérelemtől | 3, 25 |
| Környezetvédelem: iktatástól | 8 |
| Útkezelő: aláírt kérelemtől | 8, 12 |
| Kulturális igazgatóság: iktatástól | 56 |
| Szerződéstől az átadásig | 141, 163, 265 |
| CU kérelmétől az aláírt engedélykérelemig | 192, 207, 561 |

A leghosszabb várakozás egyik projektben sem a hatóságnál volt:

- az aláírt űrlap 74 napig várt az iktatásra
- az utolsó aviz után 101 nap telt el, amíg a lapok, a statika és a gépészet elkészült
- a bizonylat után 266 nap telt el a szerződésig, közben a bizonylat ideje fogyott

Ezért minden kérelemnél két dátumot kövess: mikor írták alá, és mikor kapott iktatószámot. Ha egy hét után nincs iktatószám, kérdezz rá. A szerződés napján nézd meg, meddig érvényes a bizonylat.

## Amikor változik a terv

Két projektben az iratok egy része a régi tervet írta le, mert a terv közben megváltozott:

- Az áramszolgáltató avizének napján új helyszínrajz készült: a ház és a melléképület kb. 3 méterrel arrébb került. Mind a 21 lapot újra kiadták, a memoriu és a kérelem melléklete a régi távolságokkal maradt.
- A kérelem melléklete után 12 nappal új helyszínrajz készült, nagyobb beépített területtel. A memoriu már az újat írja, a melléklet a régit.

Ezért:

- Ha légvezeték van a telek mellett, az áramszolgáltatót a vázlat után kérdezd meg, ne a kész lapsor után.
- Minden változás után nézd át újra: memoriu (telekhatár, távolságok, gerincmagasság, terület, POT), statikus és gépész rajzai, a kérelem és a melléklete.
- A lap, a memoriu és a melléklet dátuma mutatja meg, melyik maradt le.
- A legfrissebb helyszínrajz a beadási mappában is lehet, nem csak a rajzok között. A dátumot nézd, ne a mappát.

## Az engedélykérelem űrlapja

Kézzel töltik ki, utolsóként, ezért itt a legtöbb az elírás. Öt űrlapból háromban a bizonylat száma állt a projektszám helyén, és egy másik projekt OAR száma maradt benne. Egy negyediken a telek házszáma volt rossz. Csak egy volt hibátlan. Azt nem tudjuk, hogy a beadott példányban is így maradt-e.

Az űrlapot mindig a projekt saját irataiból töltsd ki, soha ne egy régi űrlapból. Beadás előtt vesd össze az iratokkal:

- a telek házszáma, és nem a megrendelő lakcíméé
- a házszám a `nr.` mezőben van, nem az `ap.` mezőben
- a dokumentáció száma a projekt száma, nem a bizonylaté
- az OAR szám és dátum ennek a projektnek az igazolásáról való, nem az előző projektéről
- a község és az irányítószám jó, ha az űrlap egy másik projekt másolata
- a melléklet területe, POT, távolság és magasság ugyanaz, mint a legfrissebb helyszínrajzon

Rekordként a `type` értéke `application`, az idézett OAR szám az `oar`, az idézett projektszám a `design_number` mezőbe kerül. A `check_record.py --project` így magától jelzi az eltérést.
