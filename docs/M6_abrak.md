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

Ugyanaz a jármű (a flow-k mindkét futásban azonosak) GLOSA nélkül és GLOSA-val. A szkript azt a keleti irányú járművet választja ki magától, amelynél a GLOSA a legtöbb megállást spórolta meg (a jelenlegi futásokban `corridor_EB.147`). GLOSA nélkül a jármű a 6 lámpából 5 előtt megáll (0 km/h). GLOSA-val a piros lámpák előtt lépcsőzetesen 25, 21, illetve 12 km/h körülire lassít, és egyszer sem áll meg. A stopvonal előtti rövid beesések a még el nem oszlott sor miatt vannak, ez volt az M7-es sorhossz-tudatos GLOSA motivációja.

## 4. Hatótáv és zavart kommunikáció

![Hatótáv és kommunikáció](media/fig_hatotav_kommunikacio.png)

- **Hatótáv:** 100 m-en nincs hatás (2,47 = alapeset). 200 és 300 m között a hatás tovább nő.
- **Kommunikáció:** pontdiagram, mert a néhány g/km-es különbség csak nem nulláról induló tengelyen látszik, egy levágott oszlop pedig eltúlozná. 20% csomagvesztés: nincs hatás. 2 s késleltetés: a CO₂ az alapeset fölé megy.

## 5. Profitálnak-e a sima autók?

![Felszerelt és felszerelés nélküli járművek](media/fig_felszerelt.png)

A folyosójárművek a tripinfo `vType` mezője alapján két csoportra bontva (`car_v2x` és `car`), saját GLOSA, v_min 3:

| Penetráció | V2X-es: megállás / jármű | Felszerelés nélküli: megállás / jármű |
| --- | --- | --- |
| 0% | – | 2,67 |
| 25% | 2,31 ± 0,05 | 2,55 ± 0,05 (−4%) |
| 50% | 1,93 ± 0,11 | 2,25 ± 0,11 (−16%) |
| 75% | 1,50 ± 0,08 | 1,82 ± 0,05 (−32%) |
| 100% | 1,17 ± 0,04 | – |

**Igen, profitálnak.** A felszerelés nélküli autó is ritkábban áll meg, ha több V2X-es autó van körülötte, mert a lassan begördülő V2X-es autó mögött ő is lassan gördül. 75%-nál a sima autók megállásszáma 32%-kal kisebb, mint az alapesetben. v_min 5 mellett ez a hatás kisebb.

## 6. Sorhossz-tudatos GLOSA (M7)

![Sorhossz-tudatos GLOSA](media/fig_sorhossz.png)

Lásd: [M7_sorhossz.md](M7_sorhossz.md). Megállás, várakozás és CO₂, v_min 3 mellett. Az időveszteség (`timeLoss`) szándékosan nem szerepel az ábrán: a beépített eszköz menet közben emeli a sebességszorzót, ezzel a SUMO viszonyítási alapját is, így ez a mérőszám a két rendszer között nem összevethető. A menetidő igen, és azonos.

## Pontosítás: a folyosó lámpái

Az M6 első változatában derült ki, hogy a folyosó-flow-k a Füredi út 6 lámpás csomópontja közül csak 4-en haladtak át: a két szélső csomópont mellett indultak, illetve értek véget. Ezt az M7-ben javítottuk (a flow-k mostantól a Balmazújvárosi úttól a Hadházi útig mennek, irányonként mind a 6 lámpán át). Az ábrák és az [EREDMENYEK.md](EREDMENYEK.md) számai már a javított, 6 lámpás folyosóra vonatkoznak.

## Stílus

- Egységes, validált kategorikus paletta (kék, narancs, türkizzöld), a CVD- és kontrasztellenőrzést a palettavalidátor futtatta. A türkizzöld 3:1 alatti kontrasztja miatt az 5. ábrán közvetlen címkék is vannak.
- Vékony vonalak, halvány rács, egyetlen y-tengely ábránként. A jelzések a lámpaszínekhez igazodnak (piros és sárga).
- Az alapeset mindenhol szaggatott, szürke referenciavonal.
