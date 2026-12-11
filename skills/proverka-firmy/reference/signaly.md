# Co znamenají signály

Nástroj vrací pole `signaly`. Každý má úroveň, text a zdroj. Tady je, jak je číst a jak je vysvětlit laikovi.

## Úrovně

| Úroveň | Význam | Jak o ní mluvit |
|---|---|---|
| `cervena` | Zásadní zjištění. | Řekni ho hned na začátku. |
| `oranzova` | Stojí za pozornost, samo o sobě nic nedokazuje. | Vysvětli, co to může znamenat, i nevinnou možnost. |
| `info` | Kontext. | Zmiň jen, když se hodí k účelu. |
| `ok` | Prověřeno, bez nálezu. | Stručně. |
| `neovereno` | Zdroj neodpověděl. | Vždy uveď. Není to „v pořádku“. |

## Jednotlivé signály

**Záznam v insolvenčním rejstříku.** Soud řeší, že firma nezvládá platit dluhy. Stav `KONKURS` znamená, že se majetek
rozprodává věřitelům. `REORGANIZACE` znamená, že firma funguje dál podle plánu schváleného soudem. `MORATORIUM` je
dočasná ochrana před věřiteli. Pozor: návrh může podat kdokoli, i šikanózně. U čerstvého řízení bez rozhodnutí o
úpadku to řekni. Odkaz ve výstupu vede na detail řízení.

**V likvidaci.** Firma se řízeně ukončuje. Nové závazky s ní uzavírat nedává smysl, pohledávky je potřeba přihlásit
likvidátorovi.

**Nespolehlivý plátce DPH.** Označení od finančního úřadu za závažné porušení povinností. Praktický dopad: kdo od
takové firmy koupí, může ručit za DPH, kterou neodvedla. Platí jen pro odběratele, kteří jsou sami plátci.

**Plátce DPH bez zveřejněného účtu.** Při platbě nad 540 000 Kč na účet, který není v registru, ručí odběratel za daň.
U menších částek je to jen drobnost.

**Nová firma.** Mladší než rok. Nemá historii ani zveřejněnou závěrku. Samo o sobě v pořádku, u velkých záloh opatrnost.

**Změna sídla nebo vedení v posledním roce.** Většinou běžná věc (stěhování, obměna). Zpozornět je na místě, když se
to sejde s dalšími signály: nové vedení, nové sídlo, chybějící závěrky a čerstvé dluhy bývají znakem „prodeje firmy
před krachem“.

**Chybějící účetní závěrky.** Firmy zapsané v obchodním rejstříku musí závěrku založit do sbírky listin nejpozději do
konce následujícího roku. Mnoho firem to nedělá ze zvyku, takže to není důkaz potíží. Znamená to ale, že se nedá
ověřit, jak firma hospodaří, a to je pro uživatele podstatná informace.

**Žádný člen statutárního orgánu.** Za firmu nemá kdo jednat. Smlouvu nemá kdo platně podepsat.

**Zápis o exekuci nebo zástavním právu.** Na podíl ve firmě je exekuce nebo je zastavený. Týká se vlastníka, ne přímo
firmy, ale vypovídá o jeho finanční situaci.

**Nízký základní kapitál.** Od roku 2014 stačí u s.r.o. 1 Kč. Nevypovídá nic o tom, kolik má firma peněz.

## Co nástroj neumí

- Tržby, zisk, dluhy: jsou v účetní závěrce (PDF ve sbírce listin), nástroj ji nečte.
- Exekuce na firmu samotnou: Centrální evidence exekucí je placená.
- Soudní spory, recenze, pověst.
- Skutečného majitele: evidence skutečných majitelů je veřejná jen částečně.
- Slovenské a jiné zahraniční firmy.
