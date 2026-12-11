#!/usr/bin/env python3
"""Stáhne účetní závěrky firmy ze sbírky listin, aby je šlo přečíst.

Použití:
    python3 zaverka.py 27082440                 # poslední zveřejněná závěrka
    python3 zaverka.py 27082440 --roky 3        # poslední tři roky
    python3 zaverka.py 27082440 --rok 2022      # konkrétní rok
    python3 zaverka.py 27082440 --seznam        # jen vypíše, které roky existují

Soubory uloží do složky ./zaverky/<IČO>/ (jde změnit přes --kam) a vypíše JSON s cestami.
Závěrky bývají PDF, často skenované. Čísla z nich čte až Claude, tento nástroj je jen stahuje.
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import sys
import urllib.request

import proverka as p

MAX_MB = 60  # větší soubory nestahujeme, jen na ně odkážeme


def soubory_listiny(detail_url: str) -> list[dict]:
    t = p._http(detail_url).decode("utf-8", "replace")
    out = []
    vzor = (r'href="(/ias/content/download\?id=[^"]+)"[^>]*>\s*<span>(.*?)</span>\s*<span>\s*'
            r'\((\d+)\s*kB(?:,\s*počet stran:\s*(\d+))?\)')
    for odkaz, nazev, kb, stran in re.findall(vzor, t, re.S):
        out.append({"nazev": html.unescape(nazev).strip(), "kb": int(kb), "stran": int(stran) if stran else None,
                    "url": "https://or.justice.cz" + html.unescape(odkaz)})
    if not out:  # jiný tvar stránky: vezmi aspoň odkazy
        for i, odkaz in enumerate(re.findall(r'href="(/ias/content/download\?id=[^"]+)"', t)):
            out.append({"nazev": f"listina-{i + 1}.pdf", "kb": 0, "stran": None,
                        "url": "https://or.justice.cz" + html.unescape(odkaz)})
    return out


def stahni(url: str, cil: pathlib.Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": p.UA})
    with urllib.request.urlopen(req, timeout=120) as r, open(cil, "wb") as f:
        while True:
            kus = r.read(1 << 16)
            if not kus:
                break
            f.write(kus)


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description="Stáhne účetní závěrky ze sbírky listin.")
    a.add_argument("ico")
    a.add_argument("--rok", type=int, help="konkrétní rok závěrky")
    a.add_argument("--roky", type=int, default=1, help="kolik posledních let stáhnout (výchozí 1)")
    a.add_argument("--seznam", action="store_true", help="jen vypsat dostupné roky")
    a.add_argument("--kam", default="zaverky", help="cílová složka")
    arg = a.parse_args(argv)

    ico = re.sub(r"\s", "", arg.ico).zfill(8)
    if not p.over_ico(ico):
        print(json.dumps({"chyba": f"'{arg.ico}' není platné IČO."}, ensure_ascii=False))
        return 2
    try:
        vse, zdroj = p.listiny(ico)
    except Exception as e:
        print(json.dumps({"chyba": f"Sbírka listin neodpovídá ({e})."}, ensure_ascii=False))
        return 1
    se_zaverkou = [l for l in vse if l["roky_zaverky"]]
    dostupne = sorted({r for l in se_zaverkou for r in l["roky_zaverky"]}, reverse=True)
    if arg.seznam or not dostupne:
        print(json.dumps({"ico": ico, "roky": dostupne, "zdroj": zdroj,
                          "poznamka": None if dostupne else "Ve sbírce listin není žádná účetní závěrka."},
                         ensure_ascii=False, indent=2))
        return 0

    chci = [arg.rok] if arg.rok else dostupne[: max(1, arg.roky)]
    slozka = pathlib.Path(arg.kam) / ico
    slozka.mkdir(parents=True, exist_ok=True)
    vysledek, hotove = [], set()
    for rok in chci:
        listina = next((l for l in se_zaverkou if rok in l["roky_zaverky"]), None)
        if not listina:
            vysledek.append({"rok": rok, "chyba": "Závěrka za tento rok ve sbírce není."})
            continue
        if listina["znacka"] in hotove:  # jedna listina může nést víc let
            continue
        hotove.add(listina["znacka"])
        try:
            for s in soubory_listiny(listina["detail"]):
                zaznam = {"rok": rok, "listina": listina["znacka"], "typ": listina["typ"], "zalozeno": listina["zalozeno"],
                          "stran": s["stran"], "kb": s["kb"], "zdroj": listina["detail"]}
                if s["kb"] > MAX_MB * 1024:
                    zaznam["chyba"] = f"Soubor má {s['kb'] // 1024} MB, nestahuji. Otevřete odkaz ve zdroji."
                else:
                    jmeno = re.sub(r"[^\w.\-]+", "_", s["nazev"])[-80:]
                    cil = slozka / f"{rok}_{jmeno}"
                    if not cil.exists():
                        stahni(s["url"], cil)
                    zaznam["soubor"] = str(cil.resolve())
                vysledek.append(zaznam)
        except Exception as e:
            vysledek.append({"rok": rok, "listina": listina["znacka"], "chyba": f"{type(e).__name__}: {e}"})
    print(json.dumps({"ico": ico, "dostupne_roky": dostupne, "stazeno": vysledek}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
