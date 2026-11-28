# Eredmények – SUMO V2X/GLOSA Debrecen

Utolsó frissítés: 2026-11-28 (M5). Forrás: `results/summary.csv`. Újragenerálás: `python experiments/run_batch.py && python analysis/aggregate.py`.

Ábrák: [M6_abrak.md](M6_abrak.md).

![Tér–idő diagram](media/fig_ter_ido.png)

**Beállítás:** a Füredi úti folyosó (1,78 km). A folyosójárművek 4 fix idejű, 90 s-os ciklusú lámpán haladnak át; RSU a Füredi út mind a 6 lámpás csomópontjánál áll (lásd az [M6_abrak.md](M6_abrak.md) pontosítását). Mérve a 400 folyosójármű, a háttérforgalom mellett. Minden érték 5 seed átlaga ± szórása. A hatótáv 200 m, ha nincs más jelölve.

## Fő eredmények

| Változat | Megállás / jármű | Várakozás (s) | Menetidő (s) | CO₂ (g/km) | Zöldre érkezés |
| --- | --- | --- | --- | --- | --- |
| S0 – nincs V2X | 2,47 ± 0,03 | 62,9 ± 0,7 | 219,4 ± 1,1 | 252,3 ± 0,8 | 40% |
| Saját GLOSA, 100%, v_min 5 | 1,99 ± 0,03 (−19%) | 53,5 ± 0,4 (−15%) | 218,4 | 248,1 (−1,7%) | 52% |
| **Saját GLOSA, 100%, v_min 3** | **1,06 ± 0,03 (−57%)** | **19,1 ± 0,5 (−70%)** | 217,6 (−0,8%) | 242,6 (−3,8%) | **75%** |
| Beépített device.glosa, 100%, v_min 5 | 1,76 ± 0,03 (−29%) | 54,5 ± 0,6 (−13%) | 218,5 | 249,7 (−1,0%) | 58% |
| Beépített device.glosa, 100%, v_min 3 | 0,70 ± 0,04 (−72%) | 24,0 ± 1,3 (−62%) | 217,8 | 239,6 (−5,0%) | 84% |

## S1 – penetrációs sor

| Penetráció | Megállás (v_min 5) | Várakozás (v_min 5) | Megállás (v_min 3) | Várakozás (v_min 3) | CO₂ (v_min 3) |
| --- | --- | --- | --- | --- | --- |
| 0% | 2,47 | 62,9 | 2,47 | 62,9 | 252,3 |
| 25% | 2,39 ± 0,07 | 60,4 | 2,37 ± 0,07 | 51,4 | 250,9 |
| 50% | 2,26 ± 0,05 | 57,4 | 2,06 ± 0,10 | 39,3 | 247,5 |
| 75% | 2,10 ± 0,05 | 55,1 | 1,53 ± 0,09 | 27,0 | 244,3 |
| 100% | 1,99 ± 0,03 | 53,5 | 1,06 ± 0,03 | 19,1 | 242,6 |

A hatás a penetrációval monoton nő, v_min 3 mellett gyorsulóan: a 75%-ról 100%-ra lépés többet hoz, mint a 0-ról 25%-ra. Ennek oka, hogy a lassító V2X-es autó mögött a sima autó is „begördül”, de egy nem felszerelt autó a sor elején elrontja az egész csapatot.

## S2 – hatótáv (50% penetráció, v_min 5)

| Hatótáv | Megállás | Várakozás (s) | CO₂ (g/km) | Zöldre érkezés |
| --- | --- | --- | --- | --- |
| 100 m | 2,47 ± 0,02 | 62,4 | 252,2 | 40% |
| 200 m | 2,26 ± 0,05 | 57,4 | 250,5 | 45% |
| 300 m | 2,15 ± 0,10 | 50,8 | 247,9 | 48% |

100 m-en a GLOSA gyakorlatilag hatástalan: 13,9 m/s-ról ennyi úton nincs mit kivárni.

## S3 – zavart kommunikáció (100% penetráció, v_min 5)

| Változat | Megállás | Várakozás (s) | Menetidő (s) | CO₂ (g/km) |
| --- | --- | --- | --- | --- |
| Zavartalan | 1,99 ± 0,03 | 53,5 | 218,4 | 248,1 |
| 20% csomagvesztés | 2,00 ± 0,04 | 53,9 | 218,5 | 248,3 |
| 2 lépés (2 s) késleltetés | 1,92 ± 0,05 | 56,2 | 220,7 | 257,0 (+3,6%) |
| Mindkettő | 1,93 ± 0,06 | 56,3 | 220,4 | 256,1 |

- A **20% csomagvesztés gyakorlatilag nem számít**: az ajánlás lépésenként újraszámolódik, és egy elveszett üzenet helyett a jármű a legutóbbi ajánlást tartja.
- A **2 s késleltetés rosszabb, mint az alapeset, bár kevesebb a megállás.** A naiv vevő 2 s-mal későbbre várja a zöldet, ezért túl lassan gördül, és elpazarolja a zöld elejét. A menetidő és a CO₂ nő (+3,6%). Tanulság: a lámpaüzenetbe időbélyeg kell, és a vevőnek korrigálnia kell a késést.

## Saját GLOSA vs. beépített device.glosa (S1 vs. S4)

- **Megállásban a beépített jobb** (v_min 3, 100%: 0,70 vs. 1,06), **várakozásban a saját** (19,1 s vs. 24,0 s). Menetidőben azonosak.
- Lehetséges okok, amelyeket az M7-ben érdemes megvizsgálni:
  1. A beépített eszköz trapéz sebességprofilt használ: lassít, tart, majd még a lámpa előtt visszagyorsít. A saját algoritmus állandó célsebességgel számol, és a `setSpeed` a lámpáig tartja.
  2. A beépített eszköz a sebességszorzót állítja, és a követési modellre bízza a többit. A saját `setSpeed` „keményebb” beavatkozás.
  3. A hatótávot a beépített eszköz a stopvonaltól méri, a saját az RSU-tól (a csomópont közepétől), ezért a beépített kb. 10–20 m-rel korábban kezd.
- A projekt egyik eredménye tehát: egy egyszerű, állandó sebességű saját modell a várakozási időben felveszi a versenyt a SUMO beépített megoldásával, a megállások számában viszont még elmarad tőle.

## Hipotézisek (a projektterv alapján)

| Hipotézis | Eredmény |
| --- | --- |
| A megállások száma a penetrációval csökken | ✅ igazolva, monoton (−19% … −57% 100%-on) |
| A menetidő alig változik | ✅ igazolva (−0,5 … −0,8%) |
| A CO₂ érezhetően csökken | ⚠️ csak részben: −1,7% (v_min 5), −3,8% (v_min 3), beépített: −5% |
| A felszerelés nélküli járművek is profitálnak | ✅ igazolva: v_min 3, 75%-nál a sima autók megállásszáma 2,47 → 1,79 (−28%) |
| Csúcsforgalomban csökken az előny | ⏳ az S5 (forgalmi terhelés) még nem futott |

## Korlátok

- A lámpaidőzítés a netconvert által generált, nem a valós debreceni. A forgalom szintetikus.
- A V2X geometriai modell (euklideszi hatótáv), hálózati szimulátor nélkül.
- 5 seed, egyetlen forgalmi szint. A szórások kicsik, a különbségek a fő változatok között többszörösen meghaladják őket.
