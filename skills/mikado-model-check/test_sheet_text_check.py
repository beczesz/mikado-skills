"""python3 -B test_sheet_text_check.py"""
import unittest
import sheet_text_check as c


def sheet(no=1, title="PLAN PARTER", cad="12345", street="Str. Exemplu, nr. 7", phase="DTAC", scale="1:50", extra="", project="EXTINDERE CASĂ", printed=None):
    text = f"""{extra}
DENUMIREA PROIECTULUI:   {project}      ADRESA IMOBILULUI
                                        {street}, Jud. Harghita, nr. cad. {cad}
BENEFICIAR:              NUME
FAZA: {phase}  12/9/2026   NR.PROIECT 01/2026   SCARA: {scale}
                                                        A - {printed or no:02}
ŞEF PROIECT              Odorheiu Secuiesc, Str. Tompa László, Nr. 2
"""
    return c.parse(f"A - {no:02} {title}", text)


class Tests(unittest.TestCase):
    def test_equal_sheets_are_silent(self):
        self.assertEqual(c.compare([sheet(1), sheet(2, "FAȚADA NORD")]), {})

    def test_each_difference_is_found(self):
        cases = {"Kataszteri szám": dict(cad="54321"), "Cím": dict(street="Str. Alta, nr. 9"), "Fázis": dict(phase="PAC"), "Projektcím": dict(project="EXTINDERE CASĂ TERASĂ"),
                 "Lapszám a fájlnévben és a lapon": dict(printed=9), "Kitöltetlen vagy hibás felirat": dict(extra="#Keynote-Key (Missing)")}
        for label, kw in cases.items():
            with self.subTest(label):
                self.assertEqual(list(c.compare([sheet(1), sheet(2), sheet(3, **kw)])), [label])

    def test_zero_level_scale_and_gap(self):
        r = c.compare([sheet(1, "PLAN DE SITUAȚIE", scale="1:300", extra="500.10 = +0.00m"), sheet(3, "PLAN DE ÎNCADRARE", scale="1:5000", extra="500.80=±0,00")])
        self.assertEqual(set(r), {"A ±0,00 abszolút szintje", "Hiányzó lapszám a mappában", "Lépték, amely nem szerepel a 169/2026-os törvény 2. mellékletében"})

    def test_opening_codes_and_sizes(self):
        plan = c.parse("A - 02 PLAN PARTER", "x" * 50, "UP - 01\n2.00\n0.90\nF8 - exist\n1.34\n0.89\nU P - 0 2\n2 .1 0\n0 .8 0\nFA - 01\nExistent UD - 02\n1.90\n0.90\n")
        table = c.parse("A - 03 TABLOU DE TÂMPLĂRIE UȘĂ", "x" * 50, "Cod unic UP - 01 UP - 02 UP - 03\n1 1 1\n0.95x2.15 0.85x2.15 0.85x2.15\nH xL (m) 0.90×2.10 0.80×2.10 0.80×2.10\n")
        self.assertEqual(plan["openings"], {"UP-01": {frozenset({2.0, .9})}, "UP-02": {frozenset({2.1, .8})}, "FA-01": set()})
        self.assertEqual(c.compare_openings([plan, table]), ["az alaprajzon van, a táblában nincs: FA-01", "a táblában van, az alaprajzokon nincs: UP-03", "UP-01: alaprajz 0.90 x 2.00, tábla 0.90 x 2.10"])
        self.assertEqual(c.compare_openings([plan]), [])

    def test_scales_levels_and_units(self):
        a = sheet(1, "PERSPECTIVE GENERALE", scale="1:2,96")
        b = sheet(2, "FAȚADA SUD", extra="PROPUNERE +6.80 +0.90")
        d = sheet(3, "SECȚIUNE AA", extra="PROPUNERE +7,00 hperete 0.70 cm")
        e = sheet(4, "SECȚIUNE CC", extra="PROPUNERE +4.10")
        r = c.compare([a, b, d, e])
        self.assertEqual(set(r), {"Lépték, amelynek nincs értelme (tábla, fotó, látvány vagy szokatlan szám)", "Legfelső szint a homlokzatokon, metszeteken és a tetőn", "Valószínű mértékegység-hiba (cm, pedig méter)"})
        self.assertNotIn("4.10", r["Legfelső szint a homlokzatokon, metszeteken és a tetőn"][0])

    def test_drawing_list(self):
        listed = c.drawing_list("A-01   PLAN PARTER       1:50\nA-02   FAȚADA NORD      1:50\nA-03   PERSPECTIVE GENERALE\nA-09   PLAN MANSARDĂ   1:50\n")
        self.assertEqual(listed[3], ("PERSPECTIVE GENERALE", ""))
        rows = c.compare_list([sheet(1), sheet(2, "FAȚADA NORD", scale="1:75"), sheet(3, "PERSPECTIVE GENERALE"), sheet(4)], listed)
        self.assertEqual([x[:5] for x in rows], ["A-02:", "A-04:", "A-09:"])

    def test_copied_drawing(self):
        detail = "soclu tencuiala mozaicata polistiren extrudat membrana bituminoasa trotuar piatra balast geotextil"
        mine = [sheet(1), sheet(2, "FAȚADA NORD"), sheet(3, "DETALIU SOCLU", extra=detail)]
        theirs = [sheet(1, street="Str. Alta, nr. 9"), sheet(7, "DETALIU SOCLU", extra=detail + " pamant", street="Str. Alta, nr. 9")]
        self.assertEqual([x[:20] for x in c.leftovers(mine, theirs)], ["A - 03 DETALIU SOCLU"])
        self.assertEqual(c.leftovers(mine, []), [])

    def test_blank_sheet(self):
        head = b"P5\n10 10\n255\n"
        self.assertEqual(c.ink(head + bytes([255]) * 100), 0)
        self.assertGreater(c.ink(head + bytes([0]) * 100), .9)
        self.assertIsNone(c.ink(b""))
        self.assertIn("Üres lap: csak pecsétmező van rajta", c.compare([dict(sheet(1), dark=0.0)]))

    def test_scan_is_listed_as_unread(self):
        self.assertIn("Nem olvasható (szkennelt) lap", c.compare([sheet(1), c.parse("A - 02 PLAN", "")]))


if __name__ == "__main__":
    unittest.main()
