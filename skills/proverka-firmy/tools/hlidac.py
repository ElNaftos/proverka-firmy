#!/usr/bin/env python3
"""Hlídání seznamu firem: řekne, co se od minulé kontroly změnilo.

Použití:
    python3 hlidac.py pridej 27082440 03024130     # přidá firmy a uloží jejich dnešní stav
    python3 hlidac.py zkontroluj                   # projde seznam a vypíše změny
    python3 hlidac.py seznam                       # co se hlídá a kdy naposled
    python3 hlidac.py odeber 27082440

Stav se ukládá do souboru hlidane-firmy.json v aktuální složce (jde změnit přes --soubor).
Je to obyčejný čitelný JSON, nic se nikam neposílá.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

import proverka as p


def otisk(v: dict) -> dict:
    """To podstatné z prověrky, co má smysl porovnávat v čase."""
    z, r = v.get("zaklad") or {}, v.get("rejstrik") or {}
    ins, d, sb = v.get("insolvence") or {}, v.get("dph") or {}, v.get("sbirka") or {}
    return {
        "nazev": z.get("nazev"),
        "sidlo": z.get("sidlo"),
        "zanik": z.get("zanik"),
        # None = zdroj neodpověděl; takovou část při porovnání přeskočíme
        "vedeni": sorted(f"{c['jmeno']} – {c['funkce']}" for c in r["statutarni_organ"]) if "statutarni_organ" in r else None,
        "vlastnici": sorted(c["jmeno"] for c in r["vlastnici"]) if "vlastnici" in r else None,
        "kapital": r.get("zakladni_kapital_kc") if "statutarni_organ" in r else None,
        "insolvence": sorted(f"{x['spisova_znacka']} ({x.get('stav') or 'stav neuveden'})" for x in ins["rizeni"])
        if "rizeni" in ins else None,
        "nespolehlivy_platce": d.get("nespolehlivy_platce"),
        "posledni_zaverka": (sb.get("roky_ucetnich_zaverek") or [None])[0] if "roky_ucetnich_zaverek" in sb else None,
    }


def rozdil(stary: dict, novy: dict) -> list[dict]:
    """Seznam změn jako {uroven, text}. Části, které se nepodařilo ověřit, se neporovnávají."""
    zmeny = []

    def add(uroven, text):
        zmeny.append({"uroven": uroven, "text": text})

    def oba(k):
        return stary.get(k) is not None and novy.get(k) is not None

    if novy.get("zanik") and not stary.get("zanik"):
        add("cervena", f"Firma zanikla ({novy['zanik']}).")
    if oba("insolvence"):
        for x in sorted(set(novy["insolvence"]) - set(stary["insolvence"])):
            add("cervena", f"Nový nebo změněný záznam v insolvenčním rejstříku: {x}.")
        for x in sorted(set(stary["insolvence"]) - set(novy["insolvence"])):
            if not any(x.split(" (")[0] == n.split(" (")[0] for n in novy["insolvence"]):
                add("info", f"Záznam v insolvenčním rejstříku zmizel: {x}.")
    if oba("nespolehlivy_platce") and stary["nespolehlivy_platce"] != novy["nespolehlivy_platce"]:
        popis = {"ANO": "nespolehlivý plátce", "NE": "plátce DPH v pořádku", "NENALEZEN": "není plátce DPH"}
        uroven = "cervena" if novy["nespolehlivy_platce"] == "ANO" else "oranzova"
        add(uroven, f"Změna u DPH: {popis.get(stary['nespolehlivy_platce'], stary['nespolehlivy_platce'])} → "
                    f"{popis.get(novy['nespolehlivy_platce'], novy['nespolehlivy_platce'])}.")
    if oba("nazev") and stary["nazev"] != novy["nazev"]:
        uroven = "cervena" if "v likvidaci" in novy["nazev"].lower() else "oranzova"
        add(uroven, f"Nový název: {stary['nazev']} → {novy['nazev']}.")
    if oba("sidlo") and stary["sidlo"] != novy["sidlo"]:
        add("oranzova", f"Nové sídlo: {novy['sidlo']} (dříve {stary['sidlo']}).")
    for klic, co in (("vedeni", "Ve vedení"), ("vlastnici", "Mezi vlastníky")):
        if oba(klic):
            for x in sorted(set(novy[klic]) - set(stary[klic])):
                add("oranzova", f"{co} přibyl: {x}.")
            for x in sorted(set(stary[klic]) - set(novy[klic])):
                add("oranzova", f"{co} skončil: {x}.")
    if stary.get("kapital") is not None and novy.get("kapital") is not None and stary["kapital"] != novy["kapital"]:
        add("info", f"Změna základního kapitálu: {stary['kapital']:,.0f} → {novy['kapital']:,.0f} Kč.".replace(",", " "))
    if oba("posledni_zaverka") and novy["posledni_zaverka"] > stary["posledni_zaverka"]:
        add("info", f"Zveřejněna nová účetní závěrka za rok {novy['posledni_zaverka']}.")
    return zmeny


def nacti(cesta: pathlib.Path) -> dict:
    if cesta.exists():
        return json.loads(cesta.read_text(encoding="utf-8"))
    return {"firmy": {}}


def uloz(cesta: pathlib.Path, data: dict) -> None:
    docasny = cesta.with_suffix(".tmp")
    docasny.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    docasny.replace(cesta)


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description="Hlídání změn u seznamu firem.")
    a.add_argument("akce", choices=["pridej", "odeber", "seznam", "zkontroluj"])
    a.add_argument("ico", nargs="*")
    a.add_argument("--soubor", default="hlidane-firmy.json")
    arg = a.parse_args(argv)
    cesta = pathlib.Path(arg.soubor)
    data = nacti(cesta)
    dnes = dt.date.today().isoformat()
    out: dict = {"soubor": str(cesta.resolve())}

    if arg.akce == "seznam":
        out["firmy"] = [{"ico": i, "nazev": f["otisk"].get("nazev"), "pridano": f["pridano"],
                         "posledni_kontrola": f["posledni_kontrola"]} for i, f in data["firmy"].items()]
    elif arg.akce == "odeber":
        out["odebrano"] = [i for i in (x.zfill(8) for x in arg.ico) if data["firmy"].pop(i, None)]
        uloz(cesta, data)
    elif arg.akce == "pridej":
        out["pridano"], out["chyby"] = [], []
        for ico in (x.replace(" ", "").zfill(8) for x in arg.ico):
            if not p.over_ico(ico):
                out["chyby"].append({"ico": ico, "chyba": "neplatné IČO"})
                continue
            v = p.prover(ico)
            if v.get("chyba"):
                out["chyby"].append({"ico": ico, "chyba": v["chyba"]})
                continue
            data["firmy"][ico] = {"pridano": dnes, "posledni_kontrola": dnes, "otisk": otisk(v)}
            out["pridano"].append({"ico": ico, "nazev": v["zaklad"]["nazev"],
                                   "varovani": [s["text"] for s in v["signaly"] if s["uroven"] == "cervena"]})
        uloz(cesta, data)
    else:  # zkontroluj
        out["zkontrolovano"], out["zmeny"], out["neovereno"] = 0, [], []
        for ico, f in data["firmy"].items():
            v = p.prover(ico)
            if v.get("chyba"):
                out["neovereno"].append({"ico": ico, "nazev": f["otisk"].get("nazev"), "duvod": v["chyba"]})
                continue
            novy = otisk(v)
            casti = [k for k in ("vedeni", "insolvence", "nespolehlivy_platce", "posledni_zaverka") if novy.get(k) is None
                     and f["otisk"].get(k) is not None]
            if casti:
                out["neovereno"].append({"ico": ico, "nazev": novy.get("nazev"),
                                         "duvod": "některé rejstříky neodpověděly: " + ", ".join(casti)})
            zm = rozdil(f["otisk"], novy)
            if zm:
                out["zmeny"].append({"ico": ico, "nazev": novy.get("nazev"), "od": f["posledni_kontrola"], "zmeny": zm})
            # části, které teď neodpověděly, si necháme z minula, ať o ně nepřijdeme
            f["otisk"] = {k: (novy[k] if novy.get(k) is not None else f["otisk"].get(k)) for k in novy}
            f["posledni_kontrola"] = dnes
            out["zkontrolovano"] += 1
        uloz(cesta, data)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
