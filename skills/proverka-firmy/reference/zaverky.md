# Jak číst účetní závěrku

`zaverka.py` stáhne soubory ze sbírky listin. Bývají to PDF o desítkách stran, někdy skenované. Tady je, jak z nich
dostat pár čísel, kterým laik rozumí.

## Postup

1. Spusť `zaverka.py <IČO> --roky 3`. Ve výstupu je u každého souboru cesta, počet stran a velikost.
2. Nečti celý soubor najednou. Najdi dvě tabulky: **rozvahu** a **výkaz zisku a ztráty**. Bývají za zprávou auditora,
   ve výroční zprávě často až ve druhé polovině. Čti po částech (například po deseti stranách).
3. Pokud je v prostředí `pdftotext`, zkus nejdřív `pdftotext -layout soubor.pdf -` a hledej řádky „AKTIVA CELKEM“,
   „Vlastní kapitál“, „Tržby“, „Výsledek hospodaření za účetní období“. U skenů text nevyjde, pak čti stránky jako obrázky.
   Když prostředí neumí číst PDF přímo, převeď stránky na obrázky (`pdftoppm -r 100 -png soubor.pdf strana`) a čti ty.
4. Závěrka bývá rozdělená do více souborů (rozvaha, výkaz, příloha, zpráva auditora). Nástroj stáhne všechny za daný
   rok; začni rozvahou a výkazem. Zpráva auditora bývá samostatná listina bez roku v názvu, najdeš ji v odkazu na
   sbírku listin.
5. Jedna závěrka obsahuje běžný i minulý rok. Ze tří souborů tak bývá čtyřletá řada. Když se čísla za stejný rok ve
   dvou souborech liší, uveď novější a zmiň to.

## Co vypsat

| Údaj | Kde je | Proč laika zajímá |
|---|---|---|
| Tržby | výkaz zisku a ztráty, řádky I. a II. | jak je firma velká |
| Výsledek hospodaření za účetní období | výkaz, řádek *** | jestli vydělává |
| Vlastní kapitál | rozvaha, pasiva A. | co by zbylo po zaplacení dluhů |
| Aktiva celkem | rozvaha | celkový majetek |
| Cizí zdroje (závazky) | rozvaha, pasiva B.+C. | kolik dluží |

U každého čísla napiš rok a stranu souboru. Zpráva má být krátká tabulka za jednotlivé roky a dvě tři věty k tomu.

## Na co si dát pozor

- **Jednotky.** Výkazy jsou většinou v tisících Kč, někdy v celých Kč nebo v milionech. Je to napsáno v záhlaví.
  Do zprávy převáděj na miliony nebo miliardy Kč.
- **Sloupce.** V rozvaze jsou u aktiv sloupce brutto, korekce, netto a minulé období. Ber netto.
- **Hospodářský rok** nemusí být kalendářní (například 1. 5. až 30. 4.). Uveď to.
- **Konsolidovaná závěrka** je za celou skupinu, ne za jednu firmu. Pokud jsou v souboru obě, ber individuální a
  řekni to.
- **Zkrácený rozsah.** Malé firmy zveřejňují jen rozvahu. Výkaz zisku a ztráty pak chybí a tržby se zjistit nedají.
  Napiš to, neodhaduj.
- **Zpráva auditora.** Pokud je výrok „s výhradou“ nebo auditor zmiňuje nejistotu ohledně dalšího trvání firmy, je to
  zásadní zjištění a patří na začátek.

## Jak čísla vyložit

Fakta zvlášť, výklad zvlášť a opatrně:

- **Záporný vlastní kapitál:** firma dluží víc, než má. Může ji držet mateřská společnost, ale bez ní je to vážné.
- **Ztráta několik let po sobě:** žije z cizích peněz. U mladých rostoucích firem běžné, u ostatních varování.
- **Prudký pokles tržeb:** zeptej se, jestli uživatel neví proč. Sám důvod nehádej.
- **Závazky mnohem vyšší než vlastní kapitál:** vyšší riziko, že při potížích nezbude na všechny věřitele.

Nikdy neříkej, že firma „zkrachuje“ nebo „je zdravá“. Říkej, co čísla ukazují.
