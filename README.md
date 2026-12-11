# Prověrka firmy

**Skill pro Claude Code, který za minutu prověří českou firmu ve veřejných rejstřících a řekne lidsky, na co si dát pozor.**

Napíšete „prověř firmu Alza“ nebo IČO. Claude projde pět státních rejstříků a odpoví česky, bez právničiny.

```text
Sberbank CZ, a.s. v likvidaci (IČO 25083325)
akciová společnost, U Trezorky 921/2, Jinonice, 15800 Praha 5

[!!] Firma je v likvidaci (má to v názvu).  (ARES)
[!!] Záznam v insolvenčním rejstříku: INS 12575/2022, stav KONKURS, zahájeno 2022-09-13.
[ !] Poslední zveřejněná účetní závěrka je za rok 2021, chybí novější.  (sbírka listin)
[ i] Dřívější názvy: Sberbank CZ, a.s., Volksbank CZ, a.s., Volksbank a.s., VB a.s.
[ok] Plátce DPH, není veden jako nespolehlivý.  (registr plátců DPH)
```

## Tři věci, které umí

1. **Prověrka.** Pět rejstříků naráz, výsledek s odkazy na zdroje.
2. **Hospodaření.** Stáhne účetní závěrky ze sbírky listin a Claude z nich vyčte tržby, zisk, vlastní kapitál a dluhy za poslední roky. I ze skenů.
3. **Hlídání.** Dáte mu seznam dodavatelů nebo odběratelů. Kdykoli se zeptáte, řekne jen to, co se změnilo: nová insolvence, nespolehlivý plátce, jiné vedení, nové sídlo.

```text
> změnilo se něco u mých dodavatelů?

[!!] Sberbank CZ: nový záznam v insolvenčním rejstříku INS 12575/2022 (KONKURS)
[ !] Alza.cz: ve vedení přibyl Aleš Zavoral, předseda představenstva
     Ostatních 14 firem beze změny.
```

## K čemu to je

- Dodavatel chce zálohu předem.
- Nový odběratel chce zboží na fakturu.
- Nastupujete do firmy, o které jste nikdy neslyšeli.
- Podepisujete nájemní smlouvu s firmou.

## Co prověří

| Zdroj | Co z něj zjistí |
|---|---|
| ARES | jestli firma existuje, jak dlouho, kde sídlí |
| Obchodní rejstřík | kdo ji vede a vlastní, co se za poslední rok změnilo, zápisy o exekuci a likvidaci |
| Registr plátců DPH | nespolehlivý plátce, zveřejněné účty |
| Insolvenční rejstřík | běžící i dřívější řízení |
| Sbírka listin | jestli firma zveřejňuje účetní závěrky |

Vše jsou veřejné zdroje bez registrace a bez klíče. Nástroj nic neukládá a nic nikam neposílá kromě dotazů do těchto rejstříků.

## Instalace

V Claude Code:

```text
/plugin marketplace add ElNaftos/proverka-firmy
/plugin install proverka-firmy@proverka-firmy
```

Pak stačí napsat:

- `prověř firmu <název nebo IČO>`
- `jak hospodaří <firma>?`
- `hlídej mi tyhle firmy: <IČO>, <IČO>…` a později `změnilo se u nich něco?`

Nástroje jdou spustit i samostatně, potřebují jen Python 3.9+:

```bash
python3 skills/proverka-firmy/tools/proverka.py 27082440 --text
python3 skills/proverka-firmy/tools/zaverka.py 27082440 --roky 3
python3 skills/proverka-firmy/tools/hlidac.py pridej 27082440 03024130
python3 skills/proverka-firmy/tools/hlidac.py zkontroluj
```

## Zásady

- **Fakt a domněnka zvlášť.** Co stojí v rejstříku, je fakt. Výklad je vždy označený.
- **Žádné nálepky.** Skill neříká, že je firma „podvodná“ ani „bezpečná“. Říká, co v rejstřících je a co ne.
- **Neověřeno není v pořádku.** Když rejstřík neodpoví, dozvíte se to.
- **Soukromí.** Data narození a adresy bydliště jednatelů skill nevrací. Prověřuje firmy, ne lidi.

## Co neumí

Exekuce na firmu (evidence je placená), soudní spory, zahraniční firmy. Není to právní rada.

## Vývoj

```bash
python3 -m unittest discover tests
```

Testy běží bez internetu. Nápady a chyby hlaste v Issues.

## Licence

MIT
