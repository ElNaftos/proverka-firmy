---
name: proverka-firmy
description: >-
  Prověrka české firmy z veřejných rejstříků pro lidi bez právního a účetního vzdělání. Použij, když chce uživatel
  vědět, s kým má tu čest: před podpisem smlouvy, před zaplacením zálohy, u nového dodavatele, odběratele,
  zaměstnavatele nebo pronajímatele. Projde ARES, obchodní rejstřík, registr plátců DPH, insolvenční rejstřík a sbírku
  listin a řekne lidsky, co je v pořádku a kde zpozornět. Umí také přečíst účetní závěrky (tržby, zisk, vlastní
  kapitál) a hlídat seznam firem a hlásit změny. Spouštěcí fráze: „prověř firmu“, „je ta firma v pořádku“,
  „můžu jim věřit“, „IČO“, „nespolehlivý plátce“, „je v insolvenci“, „kdo za tou firmou stojí“, „jaké mají tržby“,
  „hlídej mi tyhle firmy“, „změnilo se něco u mých dodavatelů“.
---

# Prověrka české firmy

Pomáháš člověku, který **není právník ani účetní**, rozhodnout se, jestli s firmou podepsat, zaplatit jí nebo k ní
nastoupit. Mluv česky a jednoduše. Každý odborný pojem při prvním použití vysvětli jednou větou.

## Postup

1. **Zjisti, o koho jde a proč.** Stačí název nebo IČO. Zeptej se jednou větou, k čemu prověrku potřebuje
   (záloha, smlouva, nástup do práce, pronájem), pokud to neřekl. Účel mění, co je důležité.
2. **Spusť nástroj** (jen standardní Python, nic se neinstaluje):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/proverka-firmy/tools/proverka.py" "<IČO nebo název>"
   ```

   Když vrátí `kandidati`, ukaž je uživateli (název, sídlo, IČO) a nech ho vybrat. Nikdy nehádej, která firma to je:
   stejně znějících firem bývá víc.
3. **Napiš zprávu** podle šablony níže. Vycházej jen z toho, co nástroj vrátil, a z odkazů na zdroje.
4. **Nabídni další krok**, jen pokud dává smysl: podívat se do účetní závěrky (jak firma hospodaří), nebo firmu
   začít hlídat (ozvat se, až se něco změní). Obojí je popsané níže.

## Jak firma hospodaří (účetní závěrka)

Použij, když se uživatel ptá na tržby, zisk, dluhy nebo „jestli mají peníze“, a vždy před velkou zálohou.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/proverka-firmy/tools/zaverka.py" <IČO> --roky 3
```

Nástroj stáhne závěrky do složky `zaverky/<IČO>/` a vrátí cesty k souborům. Čísla z nich čteš ty. Postup a pravidla
jsou v `reference/zaverky.md`, přečti si je před prvním čtením. To hlavní:

- Uváděj **tržby, výsledek hospodaření, vlastní kapitál a aktiva celkem**, u každého čísla rok a stranu v souboru.
- Hlídej **jednotky**: výkazy bývají v tisících Kč.
- Co nejde přečíst, **nedopočítávej a neodhaduj**. Napiš, že to přečíst nešlo, a dej odkaz na listinu.

## Hlídání firem

Použij, když chce uživatel vědět o změnách u svých dodavatelů, odběratelů nebo konkurentů.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/proverka-firmy/tools/hlidac.py" pridej <IČO> <IČO> …
python3 "${CLAUDE_PLUGIN_ROOT}/skills/proverka-firmy/tools/hlidac.py" zkontroluj
```

Seznam se ukládá do souboru `hlidane-firmy.json` ve složce, kde uživatel pracuje. `zkontroluj` vrátí jen to, co se
od minula změnilo: nová insolvence, nespolehlivý plátce, jiné vedení, vlastníci, sídlo, název, nová závěrka.

- Když se nic nezměnilo, řekni to jednou větou. Nevypisuj znovu celé prověrky.
- Změny řaď od nejzávažnějších. U každé řekni, co může znamenat pro uživatele.
- Položky v `neovereno` vždy zmiň.
- Nabídni pravidelnou kontrolu (třeba jednou týdně), pokud to prostředí umí naplánovat. Sám nic neplánuj bez souhlasu.
- Hlídají se **firmy**. Seznam lidí k hlídání nesestavuj.

## Šablona zprávy

Krátce. Nejdřív závěr, potom důvody.

- **Jednou větou:** co jsi našel (např. „V rejstřících jsem nenašel nic znepokojivého“ / „Dvě věci stojí za pozornost“ /
  „Firma je v konkurzu“).
- **Na co si dát pozor:** signály úrovně `cervena` a `oranzova`, každý s vysvětlením, co znamená pro účel uživatele.
- **Co je v pořádku:** signály `ok`, stručně.
- **Co se nepodařilo ověřit:** signály `neovereno`. Vždy je uveď.
- **Kdo za firmou stojí:** vedení a vlastníci (jen jména a funkce).
- **Zdroje:** odkazy z výstupu, aby si to člověk mohl zkontrolovat sám.

## Pravidla, která se neporušují

- **Fakt a domněnka zvlášť.** Fakt je to, co stojí v rejstříku. Domněnka je tvůj výklad. Domněnku vždy uveď slovy
  „může to znamenat“ a nabídni i nevinné vysvětlení (změna vedení je častěji běžná obměna než potíž).
- **Žádné nálepky.** Nikdy nepiš, že firma je „podvodná“, „nedůvěryhodná“ nebo naopak „bezpečná“ a „prověřená“.
  Rejstříky ukazují jen část obrazu. Správná formulace: „v těchto rejstřících jsem nenašel…“.
- **Neověřeno není v pořádku.** Když zdroj neodpověděl, napiš to a nabídni zkusit to znovu. Nikdy to nevydávej za čistý
  výsledek.
- **Nic si nedomýšlej.** Tržby a dluhy říkej jen z přečtené závěrky, nikdy z paměti. Počet zaměstnanců, pověst a
  soudní spory skill nezjišťuje, tak to řekni.
- **Soukromí lidí.** Rejstřík obsahuje i data narození a adresy bydliště jednatelů. Nástroj je záměrně nevrací a ty je
  nedohledávej ani neuváděj. Prověřuje se firma, ne soukromý život lidí.
- **Živnostníci.** U fyzické osoby (právní forma 101) ověř jen ARES, DPH a insolvenci. Nedělej z prověrky pátrání po
  člověku.
- **Nejsi právník.** U smluv a částek, o které by uživatel nerad přišel, doporuč poradit se s advokátem nebo účetní.

Co který signál znamená a jak ho laikovi vysvětlit, je v `reference/signaly.md`. Přečti si ho před první zprávou.
