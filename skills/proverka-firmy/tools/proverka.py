#!/usr/bin/env python3
"""Prověrka české firmy z veřejných rejstříků.

Použití:
    python3 proverka.py 27082440            # podle IČO
    python3 proverka.py "Alza.cz"           # podle názvu (vrátí kandidáty, když jich je víc)
    python3 proverka.py 27082440 --text     # stručný výpis pro člověka místo JSON

Zdroje (vše veřejné, bez registrace a bez klíče):
    ARES (základní údaje + obchodní rejstřík), registr plátců DPH (Finanční správa),
    insolvenční rejstřík (ISIR), sbírka listin (or.justice.cz).

Jen standardní knihovna Pythonu 3.9+. Nástroj nic neukládá a nikam nic neposílá
kromě dotazů do uvedených rejstříků.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

VERZE = "0.2.1"
UA = f"proverka-firmy/{VERZE} (+skill pro Claude Code)"
TIMEOUT = 25

ARES = "https://ares.gov.cz/ekonomicke-subjekty-v-be/rest"
DPH_URL = "https://adisrws.mfcr.cz/adistc/axis2/services/rozhraniCRPDPH.rozhraniCRPDPHSOAP"
ISIR_URL = "https://isir.justice.cz:8443/isir_cuzk_ws/IsirWsCuzkService"
JUSTICE = "https://or.justice.cz/ias/ui"

PRAVNI_FORMY = {
    "101": "fyzická osoba podnikající (živnostník)",
    "111": "veřejná obchodní společnost",
    "112": "společnost s ručením omezeným",
    "118": "komanditní společnost",
    "121": "akciová společnost",
    "141": "obecně prospěšná společnost",
    "205": "družstvo",
    "331": "příspěvková organizace",
    "421": "odštěpný závod zahraniční osoby",
    "706": "spolek",
    "801": "obec",
}
# Formy, které musí zakládat účetní závěrku do sbírky listin.
FORMY_SE_ZAVERKOU = {"111", "112", "118", "121", "205"}

# Záměrně úzké vzory: holé "likvidac" by chytalo každou fúzi ("zrušení bez likvidace").
RIZIKOVE_VZORY = re.compile(
    r"exekuc|zástavní práv|insolven|úpad(ek|ku|kem)|zrušen\w* s likvidací|vstoupil\w* do likvidace|"
    r"zákaz\w* (činnosti|nakládat|zcizit)|neplatnost\w* společnosti", re.I)


# ---------------------------------------------------------------- pomůcky

def _http(url: str, data: bytes | None = None, headers: dict | None = None) -> bytes:
    h = {"User-Agent": UA, "Accept": "*/*"}
    h.update(headers or {})
    posledni = None
    for _ in range(2):  # jedno opakování při výpadku
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            posledni = e
        except Exception as e:  # síť, timeout
            posledni = e
    raise posledni  # type: ignore[misc]


def _datum(s: str | None) -> dt.date | None:
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return None


def _castka(obnos: dict | None) -> float | None:
    """ARES píše částky jako '113277000;00'."""
    if not obnos or obnos.get("typObnos") != "KORUNY":
        return None
    try:
        return float(str(obnos.get("hodnota", "")).replace(";", ".").replace(" ", ""))
    except ValueError:
        return None


def _platne(zaznamy: list | None) -> list:
    """Jen zápisy, které nebyly vymazány (= aktuální stav)."""
    return [z for z in (zaznamy or []) if not z.get("datumVymazu")]


def _jmeno_osoby(c: dict) -> str:
    """Jméno bez adresy a data narození – ty do výstupu záměrně nedáváme."""
    fo = c.get("fyzickaOsoba")
    if fo:
        casti = [fo.get("titulPredJmenem"), fo.get("jmeno"), fo.get("prijmeni"), fo.get("titulZaJmenem")]
        return " ".join(x for x in casti if x)
    po = c.get("pravnickaOsoba")
    if po:
        ico = po.get("ico")
        return (po.get("obchodniJmeno") or "právnická osoba") + (f" (IČO {ico})" if ico else "")
    return "neuvedeno"


def over_ico(ico: str) -> bool:
    """Kontrolní součet IČO (modulo 11)."""
    if not re.fullmatch(r"\d{8}", ico):
        return False
    s = sum(int(ico[i]) * (8 - i) for i in range(7))
    return (11 - s % 11) % 10 == int(ico[7])


# ---------------------------------------------------------------- zdroje

def ares_hledej(nazev: str, pocet: int = 10) -> list[dict]:
    telo = json.dumps({"obchodniJmeno": nazev, "pocet": pocet}).encode()
    d = json.loads(_http(f"{ARES}/ekonomicke-subjekty/vyhledat", telo, {"Content-Type": "application/json"}))
    return [
        {
            "ico": s.get("ico"),
            "nazev": s.get("obchodniJmeno"),
            "sidlo": (s.get("sidlo") or {}).get("textovaAdresa"),
            "zanik": s.get("datumZaniku"),
        }
        for s in d.get("ekonomickeSubjekty", [])
    ]


def ares_zaklad(ico: str) -> dict:
    d = json.loads(_http(f"{ARES}/ekonomicke-subjekty/{ico}"))
    forma = str(d.get("pravniForma") or "")
    reg = d.get("seznamRegistraci") or {}
    return {
        "ico": d.get("ico"),
        "nazev": d.get("obchodniJmeno"),
        "sidlo": (d.get("sidlo") or {}).get("textovaAdresa"),
        "pravni_forma_kod": forma,
        "pravni_forma": PRAVNI_FORMY.get(forma, f"kód {forma}"),
        "vznik": d.get("datumVzniku"),
        "zanik": d.get("datumZaniku"),
        "dic": d.get("dic"),
        "platce_dph_podle_ares": reg.get("stavZdrojeDph") == "AKTIVNI",
        "v_obchodnim_rejstriku": reg.get("stavZdrojeVr") == "AKTIVNI",
        "pocet_oboru_nace": len(d.get("czNace2008") or d.get("czNace") or []),
        "zdroj": f"https://ares.gov.cz/ekonomicke-subjekty?ico={ico}",
    }


def ares_rejstrik(ico: str) -> dict:
    """Aktuální stav z obchodního rejstříku + co se měnilo za poslední rok."""
    d = json.loads(_http(f"{ARES}/ekonomicke-subjekty-vr/{ico}"))
    zaznamy = d.get("zaznamy") or []
    z = next((x for x in zaznamy if x.get("primarniZaznam")), zaznamy[0] if zaznamy else {})
    pred_rokem = dt.date.today() - dt.timedelta(days=365)

    sz = _platne(z.get("spisovaZnacka"))
    znacka = f"{sz[0].get('oddil')} {sz[0].get('vlozka')} ({sz[0].get('soud')})" if sz else None

    statutari, noví, odesli = [], 0, 0
    for organ in z.get("statutarniOrgany") or []:
        for c in organ.get("clenoveOrganu") or []:
            zapis, vymaz = _datum(c.get("datumZapisu")), _datum(c.get("datumVymazu"))
            if vymaz:
                if vymaz >= pred_rokem:
                    odesli += 1
                continue
            if zapis and zapis >= pred_rokem:
                noví += 1
            funkce = ((c.get("clenstvi") or {}).get("funkce") or {}).get("nazev") or c.get("nazevAngazma")
            statutari.append({"jmeno": _jmeno_osoby(c), "funkce": funkce, "od": c.get("datumZapisu")})

    vlastnici = []
    for klic, pole in (("spolecnici", "spolecnik"), ("akcionari", "akcionar")):
        for organ in z.get(klic) or []:
            for s in _platne(organ.get(pole)):
                osoba = s.get("osoba") or s
                podily = _platne(s.get("podil"))
                podil = None
                if podily:
                    v = podily[0].get("velikostPodilu") or {}
                    h = str(v.get("hodnota") or "")
                    podil = f"{h.replace(';00', '').replace(';', ',')} %" if v.get("typObnos") == "PROCENTA" else h
                vlastnici.append({"jmeno": _jmeno_osoby(osoba), "podil": podil, "od": s.get("datumZapisu")})

    kapital = None
    for k in _platne(z.get("zakladniKapital")):
        kapital = _castka(k.get("vklad"))
        break

    adresy = z.get("adresy") or []
    zmena_sidla = [a.get("datumZapisu") for a in _platne(adresy) if (_datum(a.get("datumZapisu")) or dt.date.min) >= pred_rokem]
    pocet_sidel = len(adresy)

    jmena = z.get("obchodniJmeno") or []
    drivejsi_nazvy = [j.get("hodnota") for j in jmena if j.get("datumVymazu")]

    poznamky = []
    for o in _platne(z.get("ostatniSkutecnosti")):
        text = (o.get("hodnota") or "").strip()
        if RIZIKOVE_VZORY.search(text):
            poznamky.append({"od": o.get("datumZapisu"), "text": text[:400]})

    return {
        "spisova_znacka": znacka,
        "stav": z.get("stavSubjektu"),
        "zapsano": z.get("datumZapisu"),
        "statutarni_organ": statutari,
        "novi_clenove_za_rok": noví,
        "odesli_clenove_za_rok": odesli,
        "vlastnici": vlastnici,
        "zakladni_kapital_kc": kapital,
        "zmena_sidla_za_rok": zmena_sidla,
        "pocet_sidel_v_historii": pocet_sidel,
        "drivejsi_nazvy": drivejsi_nazvy,
        "rizikove_poznamky": poznamky,
        "zdroj": f"https://or.justice.cz/ias/ui/rejstrik-$firma?ico={ico}",
    }


def dph(ico: str) -> dict:
    telo = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" '
        'xmlns:roz="http://adis.mfcr.cz/rozhraniCRPDPH/"><soapenv:Body>'
        f"<roz:StatusNespolehlivyPlatceRozsirenyRequest><roz:dic>{ico}</roz:dic>"
        "</roz:StatusNespolehlivyPlatceRozsirenyRequest></soapenv:Body></soapenv:Envelope>"
    ).encode()
    xml = _http(DPH_URL, telo, {"Content-Type": "text/xml; charset=utf-8",
                                "SOAPAction": '"getStatusNespolehlivyPlatceRozsireny"'})
    root = ET.fromstring(xml)
    ns = "{http://adis.mfcr.cz/rozhraniCRPDPH/}"
    st = root.find(f".//{ns}statusPlatceDPH")
    if st is None:
        return {"stav": "NEZNAMY", "zdroj": "https://adisspr.mfcr.cz/dpr/DphReg"}
    return {
        # ANO = nespolehlivý plátce, NE = plátce v pořádku, NENALEZEN = není plátce DPH
        "nespolehlivy_platce": st.get("nespolehlivyPlatce"),
        "nespolehlivy_od": st.get("datumZverejneniNespolehlivosti"),
        "pocet_zverejnenych_uctu": len(st.findall(f".//{ns}ucet")),
        "zdroj": "https://adisspr.mfcr.cz/dpr/DphReg",
    }


def insolvence(ico: str) -> dict:
    telo = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" '
        'xmlns:typ="http://isirws.cca.cz/types/"><soapenv:Body><typ:getIsirWsCuzkDataRequest>'
        f"<ic>{ico}</ic><maxPocetVysledku>20</maxPocetVysledku>"
        "</typ:getIsirWsCuzkDataRequest></soapenv:Body></soapenv:Envelope>"
    ).encode()
    xml = _http(ISIR_URL, telo, {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""'})
    root = ET.fromstring(xml)
    rizeni = []
    for d in root.iter("data"):
        g = lambda t: (d.findtext(t) or "").strip() or None  # noqa: E731
        rizeni.append({
            "spisova_znacka": f"{g('druhVec')} {g('bcVec')}/{g('rocnik')}",
            "soud": g("nazevOrganizace"),
            "stav": g("druhStavKonkursu"),
            "zahajeno": (g("datumPmZahajeniUpadku") or "")[:10] or None,
            "ukonceno": (g("datumPmUkonceniUpadku") or "")[:10] or None,
            "odkaz": g("urlDetailRizeni"),
        })
    chyba = root.findtext(".//kodChyby")
    if not rizeni and chyba and chyba != "WS2":  # WS2 = prázdný výsledek, to je v pořádku
        raise RuntimeError(f"ISIR vrátil chybu {chyba}: {root.findtext('.//textChyby')}")
    return {"rizeni": rizeni, "zdroj": "https://isir.justice.cz"}


def listiny(ico: str) -> tuple[list[dict], str | None]:
    """Všechny listiny firmy ze sbírky listin, nejnovější první. Vrací (listiny, odkaz na seznam)."""
    stranka = _http(f"{JUSTICE}/rejstrik-$firma?ico={ico}").decode("utf-8", "replace")
    m = re.search(r"vypis-sl-firma\?subjektId=(\d+)", stranka)
    if not m:
        return [], None
    url = f"{JUSTICE}/vypis-sl-firma?subjektId={m.group(1)}"
    t = _http(url).decode("utf-8", "replace")
    vysledek = []
    for radek in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        bunky = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", b))).strip()
                 for b in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", radek, re.S)]
        if len(bunky) < 5 or "/SL" not in bunky[0]:
            continue
        odkaz = re.search(r'href="\.?/?(vypis-sl-detail\?[^"]+)"', radek)
        vysledek.append({
            "znacka": bunky[0], "typ": bunky[1], "vznik": bunky[2], "doslo": bunky[3], "zalozeno": bunky[4],
            "roky_zaverky": sorted({int(r) for r in re.findall(r"účetní závěrka\s*\[(\d{4})\]", bunky[1], re.I)}),
            "detail": f"{JUSTICE}/{html.unescape(odkaz.group(1))}" if odkaz else None,
        })
    return vysledek, url


def sbirka_listin(ico: str) -> dict:
    vse, url = listiny(ico)
    if url is None:
        return {"nalezeno": False, "roky_ucetnich_zaverek": [], "zdroj": f"{JUSTICE}/rejstrik-$firma?ico={ico}"}
    roky = {r for l in vse for r in l["roky_zaverky"]}
    return {
        "nalezeno": True,
        "pocet_listin": len(vse),
        "roky_ucetnich_zaverek": sorted(roky, reverse=True)[:8],
        "posledni_listiny": [{k: l[k] for k in ("znacka", "typ", "vznik", "doslo", "zalozeno")} for l in vse[:6]],
        "zdroj": url,
    }


# ---------------------------------------------------------------- vyhodnocení

def vyhodnot(v: dict, dnes: dt.date | None = None) -> list[dict]:
    """Deterministická pravidla. Každý signál nese úroveň, text a zdroj.

    Úrovně: cervena (zásadní), oranzova (zpozornět), info (jen kontext), ok (prověřeno, v pořádku),
    neovereno (zdroj neodpověděl – NENÍ to totéž co 'v pořádku').
    """
    dnes = dnes or dt.date.today()
    s: list[dict] = []

    def add(uroven, text, zdroj):
        s.append({"uroven": uroven, "text": text, "zdroj": zdroj})

    for klic, jmeno in (("rejstrik", "obchodní rejstřík"), ("dph", "registr plátců DPH"),
                        ("insolvence", "insolvenční rejstřík"), ("sbirka", "sbírka listin")):
        if (v.get(klic) or {}).get("chyba"):
            add("neovereno", f"Zdroj {jmeno} neodpověděl, tuto část se nepodařilo ověřit.", jmeno)

    z = v.get("zaklad") or {}
    r = v.get("rejstrik") or {}
    forma = z.get("pravni_forma_kod")

    if z.get("zanik"):
        add("cervena", f"Subjekt zanikl {z['zanik']}.", "ARES")
    if "v likvidaci" in (z.get("nazev") or "").lower():
        add("cervena", "Firma je v likvidaci (má to v názvu).", "ARES")

    vznik = _datum(z.get("vznik"))
    if vznik:
        stari = (dnes - vznik).days
        if stari < 365:
            add("oranzova", f"Nová firma: vznikla {z['vznik']}, existuje méně než rok.", "ARES")
        else:
            add("ok", f"Firma existuje od {z['vznik']} ({stari // 365} let).", "ARES")

    ins = v.get("insolvence") or {}
    if "rizeni" in ins:  # zdroj opravdu odpověděl
        bezici = [x for x in ins.get("rizeni", []) if not x.get("ukonceno")]
        stare = [x for x in ins.get("rizeni", []) if x.get("ukonceno")]
        for x in bezici:
            add("cervena", f"Záznam v insolvenčním rejstříku: {x['spisova_znacka']}, stav {x.get('stav') or 'neuveden'}"
                           f"{', zahájeno ' + x['zahajeno'] if x.get('zahajeno') else ''}.", x.get("odkaz") or "ISIR")
        for x in stare:
            add("oranzova", f"Dřívější insolvenční řízení {x['spisova_znacka']} (ukončeno {x['ukonceno']}).",
                x.get("odkaz") or "ISIR")
        if not ins.get("rizeni"):
            add("ok", "V insolvenčním rejstříku není žádný záznam.", "ISIR")

    d = v.get("dph") or {}
    if not d.get("chyba"):
        np = d.get("nespolehlivy_platce")
        if np == "ANO":
            add("cervena", f"Nespolehlivý plátce DPH{' od ' + d['nespolehlivy_od'] if d.get('nespolehlivy_od') else ''}. "
                           "Odběratel může ručit za neodvedenou daň.", "registr plátců DPH")
        elif np == "NE":
            add("ok", "Plátce DPH, není veden jako nespolehlivý.", "registr plátců DPH")
            if d.get("pocet_zverejnenych_uctu") == 0:
                add("oranzova", "Plátce DPH nemá zveřejněný žádný bankovní účet. Platba nad 540 000 Kč na "
                                "nezveřejněný účet znamená ručení za daň.", "registr plátců DPH")
        elif np == "NENALEZEN":
            add("info", "Není plátce DPH.", "registr plátců DPH")

    if not r.get("chyba") and r:
        if r.get("zmena_sidla_za_rok"):
            add("oranzova", f"Změna sídla v posledním roce ({r['zmena_sidla_za_rok'][0]}).", "obchodní rejstřík")
        if r.get("pocet_sidel_v_historii", 0) >= 4:
            add("info", f"Firma měla v historii {r['pocet_sidel_v_historii']} různých sídel.", "obchodní rejstřík")
        if r.get("novi_clenove_za_rok") or r.get("odesli_clenove_za_rok"):
            add("oranzova", f"Změny ve vedení za poslední rok: {r.get('novi_clenove_za_rok', 0)} nových, "
                            f"{r.get('odesli_clenove_za_rok', 0)} odešlo.", "obchodní rejstřík")
        if forma in FORMY_SE_ZAVERKOU and not r.get("statutarni_organ"):
            add("cervena", "V rejstříku není zapsaný žádný aktuální člen statutárního orgánu.", "obchodní rejstřík")
        for p in r.get("rizikove_poznamky", []):
            add("oranzova", f"Zápis v rejstříku ({p.get('od')}): {p['text']}", "obchodní rejstřík")
        k = r.get("zakladni_kapital_kc")
        if forma == "112" and k is not None and k <= 1000:
            add("info", f"Základní kapitál je jen {k:,.0f} Kč (zákon to dovoluje).".replace(",", " "), "obchodní rejstřík")
        if r.get("drivejsi_nazvy"):
            add("info", "Dřívější názvy: " + ", ".join(r["drivejsi_nazvy"][:4]) + ".", "obchodní rejstřík")

    sb = v.get("sbirka") or {}
    if "roky_ucetnich_zaverek" in sb and forma in FORMY_SE_ZAVERKOU and vznik:
        roky = sb.get("roky_ucetnich_zaverek") or []
        # Závěrka se zakládá nejpozději do konce následujícího roku.
        ocekavany = dnes.year - 2
        if vznik.year <= ocekavany:
            if not roky:
                add("oranzova", "Ve sbírce listin jsem nenašel žádnou účetní závěrku, i když ji firma má povinně zveřejňovat.",
                    "sbírka listin")
            elif roky[0] < ocekavany:
                add("oranzova", f"Poslední zveřejněná účetní závěrka je za rok {roky[0]}, chybí novější "
                                f"(měla by být nejméně za {ocekavany}).", "sbírka listin")
            else:
                add("ok", f"Účetní závěrky zveřejňuje, poslední je za rok {roky[0]}.", "sbírka listin")
    return s


def prover(ico: str) -> dict:
    v: dict = {"ico": ico, "provereno": dt.datetime.now().isoformat(timespec="minutes"), "verze_nastroje": VERZE}
    try:
        v["zaklad"] = ares_zaklad(ico)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"chyba": f"IČO {ico} v ARES neexistuje."}
        return {"chyba": f"ARES neodpovídá ({e})."}
    except Exception as e:
        return {"chyba": f"ARES neodpovídá ({e})."}

    zdroje = [("dph", dph), ("insolvence", insolvence)]
    if v["zaklad"].get("v_obchodnim_rejstriku"):
        zdroje += [("rejstrik", ares_rejstrik), ("sbirka", sbirka_listin)]
    for klic, fce in zdroje:
        try:
            v[klic] = fce(ico)
        except Exception as e:
            v[klic] = {"chyba": f"{type(e).__name__}: {e}"}
    v["signaly"] = vyhodnot(v)
    return v


# ---------------------------------------------------------------- výpis

ZNACKY = {"cervena": "[!!]", "oranzova": "[ !]", "info": "[ i]", "ok": "[ok]", "neovereno": "[ ?]"}


def jako_text(v: dict) -> str:
    if v.get("chyba"):
        return v["chyba"]
    z, r = v["zaklad"], v.get("rejstrik") or {}
    out = [f"{z['nazev']} (IČO {z['ico']})", f"{z['pravni_forma']}, {z.get('sidlo') or 'sídlo neuvedeno'}", ""]
    for uroven in ("cervena", "oranzova", "neovereno", "info", "ok"):
        for s in v["signaly"]:
            if s["uroven"] == uroven:
                out.append(f"{ZNACKY[uroven]} {s['text']}  ({s['zdroj']})")
    if r.get("statutarni_organ"):
        out += ["", "Vedení: " + "; ".join(f"{c['jmeno']} – {c['funkce']}" for c in r["statutarni_organ"][:8])]
    if r.get("vlastnici"):
        out.append("Vlastníci: " + "; ".join(f"{c['jmeno']}" + (f" ({c['podil']})" if c.get("podil") else "")
                                             for c in r["vlastnici"][:8]))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Prověrka české firmy z veřejných rejstříků.")
    p.add_argument("firma", help="IČO (8 číslic) nebo název firmy")
    p.add_argument("--text", action="store_true", help="stručný výpis místo JSON")
    a = p.parse_args(argv)

    dotaz = a.firma.strip()
    cislo = re.sub(r"[\s/]", "", dotaz)
    if cislo.isdigit() and len(cislo) <= 8:
        ico = cislo.zfill(8)
        if not over_ico(ico):
            print(json.dumps({"chyba": f"'{dotaz}' není platné IČO (nesedí kontrolní číslice)."}, ensure_ascii=False))
            return 2
    else:
        try:
            kandidati = [k for k in ares_hledej(dotaz) if not k.get("zanik")]
        except Exception as e:
            print(json.dumps({"chyba": f"Hledání v ARES selhalo ({e})."}, ensure_ascii=False))
            return 1
        if len(kandidati) != 1:
            print(json.dumps({"kandidati": kandidati,
                              "pokyn": "Nalezeno více (nebo žádné) firem. Zeptej se uživatele, kterou myslí, "
                                       "a spusť nástroj znovu s IČO."}, ensure_ascii=False, indent=2))
            return 0
        ico = kandidati[0]["ico"]

    v = prover(ico)
    print(jako_text(v) if a.text else json.dumps(v, ensure_ascii=False, indent=2))
    return 1 if v.get("chyba") else 0


if __name__ == "__main__":
    sys.exit(main())
