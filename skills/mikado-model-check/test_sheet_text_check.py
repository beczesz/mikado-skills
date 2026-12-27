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

    def test_scan_is_listed_as_unread(self):
        self.assertIn("Nem olvasható (szkennelt) lap", c.compare([sheet(1), c.parse("A - 02 PLAN", "")]))


if __name__ == "__main__":
    unittest.main()
