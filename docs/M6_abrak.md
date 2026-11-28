# M6 – Eredményábrák

Dátum: 2026-11-28 · Újragenerálás egy paranccsal: `python analysis/plots.py` (kb. 3 s; bemenet: `results/summary.csv` és az `output/` futásai)

## 1. Tér–idő diagram

![Tér–idő diagram](media/fig_ter_ido.png)

A keleti irányú folyosójárművek pályái a 600–1200 s közötti időablakban. A piros és sárga sávok a jármű sávjának jelzését mutatják a stopvonalon. A forrás az FCD (az S0 és az S1_vmin3 100%-os futása, seed 1). A lámpaállapotokat a hálózat fix idejű programjaiból számoljuk (minden offset 0).

- **Alapeset:** lépcsős pályák. A járművek felhajtanak a piros elé, megállnak (vízszintes szakasz), majd sorban elindulnak.
- **GLOSA:** a pályák kb. 200 m-rel a lámpa előtt (az RSU-kör szélén) megtörnek. A jármű lelassít, laposabb meredekséggel gördül, és a zöld elejére ér a stopvonalhoz. A vízszintes szakaszok nagyrészt eltűnnek.

## 2. A penetráció hatása

![Penetrációs görbék](media/fig_penetracio.png)

Négy sorozat: saját és beépített GLOSA, mindkettő v_min 5 és 3 m/s-mal. A szín a rendszert, a vonalstílus és a jelölő a v_min-t kódolja. A sáv ± szórás 5 seed alapján. Minden mérőszám monoton javul a penetrációval. A v_min hatása nagyobb, mint a saját és a beépített algoritmus közti különbség.

## 3. Sebességprofil

![Sebességprofil](media/fig_sebessegprofil.png)

Ugyanaz a jármű (a flow-k mindkét futásban azonosak) GLOSA nélkül és GLOSA-val. Azt a keleti irányú járművet választja ki magától, amelynél a GLOSA a legtöbb megállást spórolta meg. GLOSA nélkül a jármű az L1, az L2 és az L3 előtt is (majdnem) megáll. GLOSA-val az L1-en és az L3-on lassítás nélkül halad át. Az L2 előtt lépcsőzetesen kb. 29, majd 21 km/h-ra lassít, az L4 előtt kb. 12 km/h-ra. Az L2 és az L4 előtti rövid, mély beesés a lámpa előtt még el nem oszlott sor miatt van, amit az algoritmus nem lát (lásd a korlátokat; ez a sorhossz-tudatos GLOSA motivációja).

## 4. Hatótáv és zavart kommunikáció

![Hatótáv és kommunikáció](media/fig_hatotav_kommunikacio.png)

- **Hatótáv:** 100 m-en nincs hatás (2,47 = alapeset). 200 és 300 m között a hatás tovább nő.
- **Kommunikáció:** pontdiagram, mert a néhány g/km-es különbség csak nem nulláról induló tengelyen látszik, egy levágott oszlop pedig eltúlozná. 20% csomagvesztés: nincs hatás. 2 s késleltetés: a CO₂ az alapeset fölé megy.

## 5. Profitálnak-e a sima autók?

![Felszerelt és felszerelés nélküli járművek](media/fig_felszerelt.png)

A folyosójárművek a tripinfo `vType` mezője alapján két csoportra bontva (`car_v2x` és `car`), saját GLOSA, v_min 3:

| Penetráció | V2X-es: megállás / jármű | Felszerelés nélküli: megállás / jármű |
| --- | --- | --- |
| 0% | – | 2,47 |
| 25% | 2,31 ± 0,10 | 2,38 ± 0,06 |
| 50% | 1,94 ± 0,18 | 2,17 ± 0,04 |
| 75% | 1,45 ± 0,10 | 1,79 ± 0,16 (−28%) |
| 100% | 1,06 ± 0,03 | – |

**Igen, profitálnak.** A felszerelés nélküli autó is ritkábban áll meg, ha több V2X-es autó van körülötte, mert a lassan begördülő V2X-es autó mögött ő is lassan gördül. 75%-nál a sima autók megállásszáma 28%-kal kisebb, mint az alapesetben. v_min 5 mellett ugyanez a hatás kisebb, de ott is látszik (2,47 → 2,11).

## Fontos pontosítás: a folyosó 4 lámpán halad át

Az ábrák készítése közben derült ki, hogy a folyosó-flow-k (`corridor_EB`, `corridor_WB`) útvonala a Füredi út **6 lámpás csomópontja közül 4-en halad át**. A két szélsőnél (a nyugati `cluster_1499371512…` és a keleti, sokágú `cluster_11392612722…`) a flow csak mellettük indul, illetve ér véget. Ennek oka, hogy a `make_corridor_flows.py` a „Füredi út” nevű élek közül a legszélsőket választotta, és ezek a két végcsomópont után kezdődnek, illetve előttük végződnek. RSU mind a 6 csomópontnál áll, de a mért járművek csak 4-et érintenek. Egy jármű 4 áthaladása adja az 1600 áthaladást 400 járműre.

A korábbi dokumentumok „6 lámpás folyosó” megfogalmazása tehát pontatlan. A számok helyesek, de 4 lámpára vonatkoznak. A folyosó kiterjesztése mind a 6 lámpára egy lehetséges következő lépés. Ez a forgalmi eredményeket megváltoztatná, és a teljes mátrix újrafuttatását igényelné (kb. 2 perc).

## Stílus

- Egységes, validált kategorikus paletta (kék, narancs, türkizzöld), a CVD- és kontrasztellenőrzést a palettavalidátor futtatta. A türkizzöld 3:1 alatti kontrasztja miatt az 5. ábrán közvetlen címkék is vannak.
- Vékony vonalak, halvány rács, egyetlen y-tengely ábránként. A jelzések a lámpaszínekhez igazodnak (piros és sárga).
- Az alapeset mindenhol szaggatott, szürke referenciavonal.
