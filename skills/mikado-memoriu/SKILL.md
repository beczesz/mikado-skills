---
name: mikado-memoriu
description: "Román nyelvű memoriu de arhitectură írása vagy frissítése a Mikado iroda formátumában, a 169/2026-os törvény szerint, tervlapokból és projektadatokból. Akkor használd, amikor valaki építészeti műszaki leírást kér, például: írj memoriut, memoriu tehnic, memoriu de arhitectură, frissítsd a memoriut."
---

# Mikado memoriu

Román nyelvű építészeti memoriut ír a tervlapokból és a projektadatokból. Tervezetet készít: a tartalmáért az építész és a szakági tervezők felelnek.

Állapot: v0.4.0. Egy projekten készült, és összevetettük az iroda négy memoriujával (2026) és hat archív memoriuval (2019-2023). Két lezárt projekten vakpróba is volt: a tervezet az iratokban meglévő adatok 78, illetve 73%-át hozta ugyanúgy, mint a kész memoriu. A két tervezet 296 számából egy sem volt kitalált. Az építész még nem nézte át.

## Alapszabályok

1. Semmit ne találj ki. Minden adat tervlapról, iratból vagy a felhasználótól jön.
2. Ami hiányzik: `[DE COMPLETAT]`, és ha tudod, írd mellé, melyik iratból pótolható.
3. Ami ellentmondásos: írd be a valószínűbb értéket `[DE VERIFICAT]` jelöléssel, és mindkét értéket vedd fel a kérdéslistára a lapszámokkal.
4. Szerkezeti, tűzvédelmi, energetikai és geotechnikai adatot, POT-ot és CUT-ot soha ne becsülj.
5. Más projektből ne vegyél át adatot. Kivétel az iroda fejléce.
6. A megfelelést az építész és a szakági tervezők nyilatkozzák, nem te.

## 1. Adatgyűjtés

Kérd vagy keresd meg:

- a teljes PDF-tervcsomagot, a felméréssel (releveu) együtt
- certificat de urbanism (CU), extras CF, ridicare topografică
- studiu geotehnic a verifikátor lapjával, meglévő épületnél expertiză tehnică
- tema de proiectare, a kiadott avizek (víz, áram, gáz), dovada OAR
- az iroda egy friss memoriuját, csak a fejléc és a forma miatt

Hol keresd: a projektmappa `CU`, `CF`, `GEO`, `TOPO`, `AVIZE`, `DOKUMENTUMOK` és `STATIKA` almappájában. A mappa leírása: [folder-template.md](../mikado-model-check/folder-template.md). A legtöbb hiányzó adat ezekben van, ezért előbb ezeket olvasd el, és csak utána kérdezz. A `CI` mappában személyi iratok vannak, azt ne nyisd meg.

**Adatok rangsora, ha két irat mást mond:** telekadat a CF-ből, szabályozás a CU-ból, talaj a geotechnikai tanulmányból, méret és anyag a legfrissebb tervlapról. A tema és a régi memoriu csak utánuk jön. Az eltérést mindig vedd fel a kérdéslistára.

Olvasd el minden lap szövegét, és a fontos lapokat képként is nézd meg: a bútorozás például elárulhat egy rossz helyiségnevet. Hiányzó irat miatt ne állj meg, jelöld és haladj tovább.

**Ami a vakpróbán kimaradt, pedig megvolt a forrásokban.** Ezeket külön keresd meg:

- a PUG száma és a jóváhagyó HCL: a CU első oldalán
- a telek szélessége és mélysége, a szomszéd épületek, melyik oldalon van út: helyszínrajz, felmérés
- a beépített terület épületenként összeadva. A helyszínrajz összesítőjéből kimaradhat egy melléképület
- a lakóterület (suprafața locuibilă): a helyiséglistából
- a meglévő épületnél a korábbi átalakítások és a meglévő hőszigetelés: expertiză
- ami megmarad: fák, párkány, régi részletek
- a megrendelő kívánságai (fűtés, napelem, anyagok, bejárat): az aláírt témában
- a ház és a telek szöveges leírása: a környezetvédelmi értesítésben (notificare), ha van. Ez korábbi állapot lehet
- a legfrissebb helyszínrajz: a beadási mappában is nézd meg, és a lap dátuma döntsön

**Ami egyik iratban sincs, azt kérdezd meg az építésztől**, egyben, a munka elején:

1. Mi a fő gondolat, miért oda és úgy került a ház?
2. Mit kért kifejezetten a megrendelő, és mit nem enged megváltoztatni?
3. Mi az épület története, miért kell az átalakítás?
4. Mi a fűtés, és lesz-e napelem? Ugyanaz van-e a témában, a környezetvédelmi értesítésben és a gépész tervében? Volt, ahol három irat két választ adott.
5. Honnan jön az anyag, van-e saját fa, bontott anyag?
6. Mi lesz az esővízzel, mekkora a burkolt felület?
7. Hány hónap a kivitelezés, milyen szakaszokban?

## 2. Melyik tartalom kell

A 169/2026-os törvény (CATUC) 2026-08-25 óta hatályos. Minden alkalommal nézd meg, módosult-e. Szöveg: https://cgrbv.ro/wp-content/uploads/2026/08/CATUC-Legea_169_2026_Cod_Urbanism.pdf

- 2. melléklet: az építési engedély tervének teljes tartalma. A memoriu pontjai: 1.4.2.
- 3. melléklet: egyszerűsített tartalom, csak falusi egylakásos háznál, legfeljebb P+M szintszámmal és 150 mp összes beépített szintterülettel.
- A korábban kiadott certificat de urbanism érvényes marad az 582. cikk (4) bekezdése szerint.
- A CU megnevezheti a mellékletet és a kért iratokat. Akkor azt kövesd.

A memoriunak két formája van, a fázis dönti el, melyik kell:

| | Proiect de idee | PAC (régi nevén DTAC) |
|---|---|---|
| Szabályozás (1.2, 1.3) | ami ismert, a többi jelölve | CU száma, dátuma, érvényessége, UTR vagy zóna, POT és CUT maximum, engedett szintszámok |
| Szakvélemények | „urmează” | szám, dátum, készítő, fő megállapítás |
| Táblázat (2.2) | meglévő és javasolt | még egy oszlop: maxim admis prin CU |
| Hulladék, parkolás, közművek | röviden | részletesen |
| Organizare de șantier | egy bekezdés | munkavédelmi jogszabályokkal, a két organizációs lappal egyezően |
| Program de execuție | nem kell | szakaszok hónapokkal, ha megadták |
| Záradék | költségbecslésre való, engedélyhez és kivitelezéshez nem használható | nincs ilyen mondat |

Ha a lapok fázisa és a kért fázis eltér, kérdezz rá.

Új háznál, homlokzat-felújításnál és műemléknél más a szerkezet: [variants.md](variants.md). Borító, borderou, tema és átadási jegyzőkönyv: [written-pieces.md](written-pieces.md).

| 1.4.2 pont | Fejezet a memoriuban |
|---|---|
| a | 1.4 |
| b | 1.5 és 3.1 |
| c | 1.3, 2 és 3 |
| d | 5 |
| e | 4 |
| f, g, h, i | 5 |
| j | 3.6 és 5 |
| k | 5 |

Meglévő épületnél (1.4.4) kell még analiză diagnostic, expertiză vagy evaluare, és részletes felmérés.

## 3. Szerkezet

Fejléc az iroda adataival, lent „pagina N”.

1. **DATE GENERALE**: Faza, Denumirea proiectului, Amplasament, Beneficiar, Proiectant general, Nr. proiect, Data
   - 1.1 Regimul juridic
   - 1.2 Regimul economic
   - 1.3 Regimul tehnic
   - 1.4 Situația existentă
   - 1.5 Intervenții preconizate
2. **DATE TEHNICE**
   - 2.1 Structura construită
   - 2.2 Dimensiuni de gabarit și indici
   - 2.3 Clasa de consecințe și clasa de importanță
3. **DATELE ARHITECTURALE (Culori și specificații)**
   - 3.1 Organizarea funcțională
   - 3.2 Volumetrie și integrare în context
   - 3.3 Finisaje exterioare
   - 3.4 Stratificații propuse
   - 3.5 Protecția împotriva umidității
   - 3.6 Amenajări exterioare și împrejmuire
4. **MODUL DE ÎNDEPLINIRE A CERINȚELOR FUNDAMENTALE**
5. **ACCES, UTILITĂȚI, VECINĂTĂȚI ȘI MEDIU**
6. **ORGANIZARE DE ȘANTIER**
7. **PROGRAM DE EXECUȚIE**

A végén hely, dátum és aláírás, üresen.

### Mi kerül az egyes részekbe

- **1.1–1.3**: a certificat de urbanism és az extras CF adatai. Ha nincs meg az irat, `[DE COMPLETAT]`.
  Vesd össze a CU-t a tervvel, és minden eltérést vegyél fel a kérdéslista elejére: szerepel-e a javasolt szintszám az engedett szintszámok **listájában** (a D+P+M nem ugyanaz, mint a D+P vagy a P+1+M), belefér-e a POT és a CUT, teljesül-e a telekhatár-, az épülettávolság- és a tetőfeltétel, milyen avizt és tanulmányt kér.
- **1.4**: a meglévő épületek rendeltetése, szintszáma, szerkezete, állapota, a felmérés alapján.
- **1.5**: a bontás, átalakítás és bővítés tételesen. Minden tételhez legyen tervlap.
- **2.2**: bilanț teritorial táblázat, épületenként és összesen, meglévő és javasolt oszloppal: suprafața terenului, Sc, Sd, Su, POT, CUT, regim de înălțime, H cornișă, H coamă, carosabil, pietonal, spații verzi, parcări. Ellenőrizd számolással:
  - az összes Sc és Sd az épületek összege, a bontott épület nélkül
  - POT = Sc összesen / telek x 100, CUT = Sd összesen / telek. A tető vetülete nem Sc
  - spații verzi = telek - **Sc** - carosabil - pietonal. Az egyik mintában kimaradt a levonásból a beépített terület
  - ha a CF és a felmérés mást ad, mindkettőt írd le, forrással
- **2.3**: a következményosztály a 6. melléklet és a 370. cikk szerint:

| Clasa de consecințe | Régi kategória | Clasa de importanță |
|---|---|---|
| CC1 | D, redusă | IV |
| CC2 | C, normală | III |
| CC3 | B, deosebită | II |
| CC4 | A, excepțională | I |

  A „D – importanță normală” hibás párosítás, régi memoriukban előfordulhat. CC1 esetén a tervezők vállalják a felelősséget (441. cikk), CC2-nél attestált verificator kell (442. cikk). Az osztályt a tervező erősíti meg. Ha a CU verifikátort kér, akkor CC1 esetén is kell.
- **2.1 és 4 a)**: vesd össze a geotechnikai tanulmány feltételét a beavatkozással. Ha a tanulmány nem enged jelentős többletterhet, de a terv tetőteret vagy betonfödémet ad hozzá, az kérdés a statikusnak, nem fogalmazási ügy. Ahol ag ≥ 0,15 g és a beavatkozás a teljes szerkezetet érinti, a szakvéleménynek a szeizmikus kockázati osztályt is meg kell adnia (2. melléklet, 1.4.4 c).
- **3.1**: helyiséglista szintenként, területtel, a lapok szerint.
- **3 sorrendje a kész memoriukban**: koncepció, funkció, homlokzat és színek (NCS), lábazat, tető rétegei, ereszcsatorna, nyílászárók és a beépítésük, padlók rétegei, fűtés, terasz, kandalló, parkolás és hulladék. Az elemeket ebben a sorrendben keresd a lapokon.
- **3.3–3.4**: anyag, szín, vastagság, rétegrend csak akkor, ha tervlapon szerepel.
- **4**: mind a nyolc követelmény a 386. cikk szerint: a) rezistență mecanică și stabilitate; b) securitate la incendiu; c) igienă, sănătate și mediu înconjurător; d) siguranța și accesibilitatea în exploatare; e) protecție împotriva zgomotului; f) economie de energie și izolare termică; g) utilizare sustenabilă a resurselor naturale; h) emisii în mediul exterior al construcțiilor. Mindegyikhez csak igazolható adat.
- **5**: közművenként külön: meglévő, javasolt, forrás. A hálózat léte és a bekötés két külön dolog: az aviz igazolhat vízhálózatot ott is, ahol a memoriu kutat ír. Ha nincs csatornahálózat, a saját megoldás (medence, tisztító) a rajzra is kell.
- **5**: megközelítés, közművek, távolságok a telekhatártól, szomszédok, hulladék, környezetvédelmi irat. A 268. cikk (2) bekezdése szerint egylakásos háznál általában nem kell környezetvédelmi hatósági irat, kivéve védett természeti területen. Állattartó melléképületnél ez a mentesség nem érvényes.
- **7**: időtartam csak akkor, ha megadták.

### Szokásos mondatok

- „Prezenta documentație s-a întocmit la solicitarea beneficiarului.”
- „Lucrările se vor executa cu respectarea proiectului și a normelor în vigoare.”
- „Orice modificare față de proiect se face numai cu acordul proiectantului.”
- „Organizarea de șantier se va realiza în incinta proprietății.” (csak ha igaz)

## 4. Régi jogszabályok cseréje

| Régi memoriuban | Most |
|---|---|
| Legea 50/1991 | Legea 169/2026 |
| Legea 10/1995 | nagyrészt Legea 169/2026 (576. cikk) |
| Legea 90/1996 | Legea 319/2006 és HG 1425/2006 |
| Ord. MMPS 255/1995 | HG 1048/2006 |
| Ord. MI 775/1998 | Legea 307/2006 és Ord. 163/2007 |
| P100-92, P100-2006 | P 100-1/2013; a P 100-1/2025 2028-12-21-től kötelező |

Építkezési munkavédelem: HG 300/2006. A táblázat egy részét nem hivatalos szövegből ellenőriztük, főleg a 255/1995 és a 775/1998 utódját. Beadás előtt nézd meg mindegyik hatályát.

## 5. Ellenőrzőlista

**Más projekt maradéka.** A memoriu mindig egy régebbi másolatából készül, és a maradék az utolsó fejezetekben szokott lenni. Fejezetenként nézd meg:

- [ ] A kataszteri szám, az utca, a házszám és a telek területe egyezik a CF-fel, a CU-val, a tema szövegével és **minden tervlap** pecsétjével. A szomszéd telek száma is előfordult már. Programmal: `sheet_text_check.py` a `mikado-model-check` skillben.
- [ ] Minden épület, helyiség, anyag, szín és készülék szerepel a tervlapokon. Gázkazán gázhálózat nélkül, vagy másik épületrész a leírásban: maradék.
- [ ] Nincs kétszer ugyanaz a bekezdés, és nincs régi dátum.
- [ ] A táblázat **minden** cellája ennek a projektnek a száma. Egy bennmaradt Sd elrontja a CUT-ot is.

**Tartalom**

- [ ] A törvény minden pontja szerepel, vagy jelölve van a hiánya.
- [ ] A területek összege egyezik. A galéria és az alacsony tetőtér külön jelölve.
- [ ] Szintek, magasságok, falvastagságok és padlók egyeznek a lapok között.
- [ ] A felmérés és a javaslat ugyanazt az épületet mutatja. A bontási terv is.
- [ ] A projekt címében szereplő minden épülethez és munkához van tervlap: saját alaprajz, tető és homlokzat. Egy melléképület, amelyet a ház lapjának széle levág, nincs megtervezve.
- [ ] Nincs üres lap a csomagban, és nincs más projektből átvett rajz. Programmal: `sheet_text_check.py --other <korábbi projekt PDF-mappája>`.
- [ ] A nyílászárók kódja és mérete ugyanaz az alaprajzon és a táblában. A memoriu csak egyező méretet írjon le.
- [ ] Az átvett részletrajz rétegei ennek a háznak a rétegei: falvastagság, padlófűtés, helyiségnév, lábazat.
- [ ] A ±0,00 abszolút szintje, a gerinc és az eresz magassága ugyanaz a memoriuban, a helyszínrajzon, a metszeten és a homlokzaton.
- [ ] A lépcső fellépőinek száma, a kémény, a hőszigetelés vastagsága ugyanaz a szövegben és a rajzon.
- [ ] A borderou lapszámai, címei és léptékei egyeznek a lapokkal (`--borderou`).
- [ ] Az Amplasament a telek címe, nem a megrendelő lakcíme.
- [ ] A CU minden feltételére van válasz.
- [ ] A mértékegységek jók.
- [ ] A meglévő és a javasolt oszlop nincs felcserélve, és a maximum POT és CUT a saját sorában áll.
- [ ] A fűtés, a melegvíz és a napelem ugyanaz, mint a gépész és a villanyos tervében. A szigetelés anyaga ugyanaz, mint a statikus memoriujában.
- [ ] A memoriu nem régebbi a lapoknál. Ha a ház arrébb került, a távolságok és a magasságok is változtak.
- [ ] Az építés kezdetét annak a hivatalnak jelentik be, amelyik az engedélyt adja.
- [ ] Hibát vagy eltérést leíró mondat csak az építész döntésére kerül ki a szövegből.
- [ ] ș és ț betűk, nem ş és ţ.
- [ ] Nincs benne más megrendelő adata.

## 6. Átadás

- Szerkeszthető dokumentum.
- Külön kérdéslap: elöl a hiányzó iratok, utána az ellentmondások táblázata lapszámokkal.
- Rövid üzenet arról, mi hiányzik még.
- Az aláírás és a pecsét helye üres marad.
- Projektadat, kész memoriu és tervlap nem kerül ebbe a repóba, mert nyilvános.
