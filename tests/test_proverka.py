"""Testy pravidel. Běží bez internetu."""
import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills" / "proverka-firmy" / "tools"))
import proverka as p  # noqa: E402

DNES = dt.date(2026, 12, 11)


def zaklad(**kw):
    z = {"nazev": "Test s.r.o.", "pravni_forma_kod": "112", "vznik": "2015-01-01", "zanik": None}
    z.update(kw)
    return z


def urovne(v, uroven):
    return [s["text"] for s in p.vyhodnot(v, DNES) if s["uroven"] == uroven]


class Ico(unittest.TestCase):
    def test_platne(self):
        self.assertTrue(p.over_ico("27082440"))

    def test_neplatne(self):
        self.assertFalse(p.over_ico("12345678"))
        self.assertFalse(p.over_ico("123"))


class Pravidla(unittest.TestCase):
    def test_zdrava_firma_nema_varovani(self):
        v = {"zaklad": zaklad(), "insolvence": {"rizeni": []},
             "dph": {"nespolehlivy_platce": "NE", "pocet_zverejnenych_uctu": 2},
             "rejstrik": {"statutarni_organ": [{"jmeno": "A"}]},
             "sbirka": {"roky_ucetnich_zaverek": [2024, 2023]}}
        self.assertEqual(urovne(v, "cervena"), [])
        self.assertEqual(urovne(v, "oranzova"), [])
        self.assertEqual(len(urovne(v, "ok")), 4)

    def test_insolvence_je_cervena(self):
        v = {"zaklad": zaklad(), "insolvence": {"rizeni": [
            {"spisova_znacka": "INS 1/2025", "stav": "KONKURS", "zahajeno": "2025-01-01", "ukonceno": None}]}}
        self.assertEqual(len(urovne(v, "cervena")), 1)

    def test_ukoncena_insolvence_je_jen_oranzova(self):
        v = {"zaklad": zaklad(), "insolvence": {"rizeni": [
            {"spisova_znacka": "INS 1/2015", "stav": "ODSKRTNUTO", "ukonceno": "2016-01-01"}]}}
        self.assertEqual(urovne(v, "cervena"), [])
        self.assertEqual(len(urovne(v, "oranzova")), 1)

    def test_nespolehlivy_platce(self):
        v = {"zaklad": zaklad(), "dph": {"nespolehlivy_platce": "ANO"}}
        self.assertEqual(len(urovne(v, "cervena")), 1)

    def test_vypadek_zdroje_neni_ok(self):
        v = {"zaklad": zaklad(), "insolvence": {"chyba": "timeout"}}
        self.assertEqual(len(urovne(v, "neovereno")), 1)
        self.assertFalse(any("insolvenčním" in t for t in urovne(v, "ok")))

    def test_chybejici_zaverky(self):
        v = {"zaklad": zaklad(), "sbirka": {"roky_ucetnich_zaverek": [2021]}}
        self.assertTrue(any("2021" in t for t in urovne(v, "oranzova")))

    def test_nova_firma_nemusi_mit_zaverku(self):
        v = {"zaklad": zaklad(vznik="2026-03-01"), "sbirka": {"roky_ucetnich_zaverek": []}}
        o = urovne(v, "oranzova")
        self.assertTrue(any("Nová firma" in t for t in o))
        self.assertFalse(any("závěrk" in t for t in o))

    def test_fuze_bez_likvidace_neni_riziko(self):
        self.assertIsNone(p.RIZIKOVE_VZORY.search("zrušení společnosti bez likvidace v důsledku fúze"))
        self.assertIsNotNone(p.RIZIKOVE_VZORY.search("korporace byla zrušena s likvidací"))
        self.assertIsNotNone(p.RIZIKOVE_VZORY.search("Na podíl byla nařízena exekuce"))

    def test_jmeno_bez_osobnich_udaju(self):
        c = {"fyzickaOsoba": {"jmeno": "Jan", "prijmeni": "Novák", "datumNarozeni": "1970-01-01",
                              "adresa": {"textovaAdresa": "Tajná 1"}}}
        self.assertEqual(p._jmeno_osoby(c), "Jan Novák")


class Hlidani(unittest.TestCase):
    def setUp(self):
        import hlidac
        self.h = hlidac
        self.stary = {"nazev": "A s.r.o.", "sidlo": "X 1", "zanik": None, "vedeni": ["Jan Novák – Jednatel"],
                      "vlastnici": ["Jan Novák"], "kapital": 200000.0, "insolvence": [],
                      "nespolehlivy_platce": "NE", "posledni_zaverka": 2023}

    def test_beze_zmeny(self):
        self.assertEqual(self.h.rozdil(self.stary, dict(self.stary)), [])

    def test_nova_insolvence_je_cervena(self):
        novy = dict(self.stary, insolvence=["INS 5/2026 (NEVYRIZENA)"])
        z = self.h.rozdil(self.stary, novy)
        self.assertEqual([x["uroven"] for x in z], ["cervena"])

    def test_zmena_vedeni(self):
        novy = dict(self.stary, vedeni=["Petr Svoboda – Jednatel"])
        texty = [x["text"] for x in self.h.rozdil(self.stary, novy)]
        self.assertTrue(any("přibyl: Petr Svoboda" in t for t in texty))
        self.assertTrue(any("skončil: Jan Novák" in t for t in texty))

    def test_vypadek_zdroje_nehlasi_zmenu(self):
        novy = dict(self.stary, insolvence=None, vedeni=None, nespolehlivy_platce=None)
        self.assertEqual(self.h.rozdil(self.stary, novy), [])

    def test_nespolehlivy_platce(self):
        novy = dict(self.stary, nespolehlivy_platce="ANO")
        self.assertEqual(self.h.rozdil(self.stary, novy)[0]["uroven"], "cervena")


if __name__ == "__main__":
    unittest.main()
