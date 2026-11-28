# Eredmények – SUMO V2X/GLOSA Debrecen

Utolsó frissítés: 2026-11-28 (M7: a folyosó kiterjesztve mind a 6 lámpára, sorhossz-tudatos GLOSA). Forrás: `results/summary.csv`. Újragenerálás: `python experiments/run_batch.py && python analysis/aggregate.py && python analysis/plots.py`. Ábrák: [M6_abrak.md](M6_abrak.md), [M7_sorhossz.md](M7_sorhossz.md).

![Tér–idő diagram](media/fig_ter_ido.png)

**Beállítás:** a Füredi úti folyosó a Balmazújvárosi úttól a Hadházi útig (kelet felé 2,14 km). A folyosójárművek irányonként **6 fix idejű, 90 s-os ciklusú lámpán** haladnak át, mindegyiknél RSU áll. Mérve a 400 folyosójármű, a háttérforgalom mellett. Minden érték 5 seed átlaga ± szórása. A hatótáv 200 m, ha nincs más jelölve.

## Fő eredmények (100% penetráció)

| Változat | Megállás / jármű | Várakozás (s) | Menetidő (s) | CO₂ (g/km) | Zöldre érkezés |
| --- | --- | --- | --- | --- | --- |
| S0 – nincs V2X | 2,67 ± 0,05 | 66,4 ± 0,7 | 254,8 ± 1,8 | 247,2 ± 1,3 | 58% |
| Saját GLOSA, v_min 5 | 2,23 ± 0,03 (−16%) | 61,0 ± 0,8 (−8%) | 254,0 | 244,0 (−1,3%) | 66% |
| **Saját GLOSA, v_min 3** | **1,17 ± 0,04 (−56%)** | **24,6 ± 1,2 (−63%)** | 252,5 (−0,9%) | 239,3 (−3,2%) | **81%** |
| Saját, sorhossz-tudatos, v_min 3 | 1,18 ± 0,08 (−56%) | 24,2 ± 1,9 (−64%) | 252,3 | 238,8 (−3,4%) | 81% |
| Beépített device.glosa, v_min 5 | 2,10 ± 0,04 (−21%) | 61,8 ± 0,7 (−7%) | 253,6 | 244,8 (−1,0%) | 68% |
| Beépített device.glosa, v_min 3 | 1,07 ± 0,03 (−60%) | 33,0 ± 0,6 (−50%) | 253,0 | 236,9 (−4,2%) | 83% |

## S1 – penetrációs sor (saját GLOSA)

| Penetráció | Megállás (v_min 5) | Várakozás (v_min 5) | Megállás (v_min 3) | Várakozás (v_min 3) | CO₂ (v_min 3) |
| --- | --- | --- | --- | --- | --- |
| 0% | 2,67 | 66,4 | 2,67 | 66,4 | 247,2 |
| 25% | 2,60 ± 0,06 | 64,6 | 2,50 ± 0,03 | 54,2 | 246,0 |
| 50% | 2,45 ± 0,03 | 62,5 | 2,10 ± 0,10 | 41,9 | 242,6 |
| 75% | 2,32 ± 0,03 | 61,6 | 1,58 ± 0,06 | 30,8 | 240,3 |
| 100% | 2,23 ± 0,03 | 61,0 | 1,17 ± 0,04 | 24,6 | 239,3 |

A hatás a penetrációval monoton nő, v_min 3 mellett gyorsulóan.

## Profitálnak-e a sima autók? (saját GLOSA, v_min 3)

| Penetráció | V2X-es: megállás | Felszerelés nélküli: megállás |
| --- | --- | --- |
| 0% | – | 2,67 |
| 25% | 2,31 ± 0,05 | 2,55 ± 0,05 (−4%) |
| 50% | 1,93 ± 0,11 | 2,25 ± 0,11 (−16%) |
| 75% | 1,50 ± 0,08 | 1,82 ± 0,05 (−32%) |
| 100% | 1,17 ± 0,04 | – |

**Igen:** a lassan begördülő V2X-es autó mögött a sima autó is begördül, 75%-nál a megállásai 32%-kal ritkábbak.

## S6 – sorhossz-tudatos GLOSA (M7, v_min 3)

| Penetráció | Megállás: saját | Megállás: sorhossz-tudatos | Ebből a V2X-es autók: saját → sorhossz-tudatos |
| --- | --- | --- | --- |
| 25% | 2,50 ± 0,03 | 2,36 ± 0,08 (−6%) | 2,31 → **2,01 (−13%)** |
| 50% | 2,10 ± 0,10 | 1,97 ± 0,06 (−6%) | 1,93 → 1,76 (−9%) |
| 75% | 1,58 ± 0,06 | 1,49 ± 0,05 (−6%) | 1,50 → 1,41 (−6%) |
| 100% | 1,17 ± 0,04 | 1,18 ± 0,08 (0%) | 1,17 → 1,18 |

A sor figyelembevétele **alacsony és közepes penetráción segít**, mert ott a felszerelés nélküli autók valódi sorokat építenek a piros előtt. 100%-on már nincs mit javítania, mert a GLOSA-s autók begördülnek, és alig van álló sor. A várakozás és a menetidő nem romlik. Részletek: [M7_sorhossz.md](M7_sorhossz.md).

## S2 – hatótáv (50% penetráció, v_min 5)

| Hatótáv | Megállás | Várakozás (s) | CO₂ (g/km) | Zöldre érkezés |
| --- | --- | --- | --- | --- |
| 100 m | 2,67 ± 0,03 | 65,8 | 246,7 | 58% |
| 200 m | 2,45 ± 0,03 | 62,5 | 245,2 | 62% |
| 300 m | 2,34 ± 0,05 | 56,6 | 244,1 | 63% |

100 m-en a GLOSA hatástalan: 14 m/s-ról ennyi úton nincs mit kivárni.

## S3 – zavart kommunikáció (100% penetráció, v_min 5)

| Változat | Megállás | Várakozás (s) | Menetidő (s) | CO₂ (g/km) |
| --- | --- | --- | --- | --- |
| Zavartalan | 2,23 ± 0,03 | 61,0 | 254,0 | 244,0 |
| 20% csomagvesztés | 2,24 ± 0,04 | 61,0 | 253,9 | 244,2 |
| 2 lépés (2 s) késleltetés | 2,36 ± 0,09 (+6%) | 66,8 | 262,2 (+3%) | 262,1 (+7,4%) |
| Mindkettő | 2,32 ± 0,06 | 65,0 | 259,9 | 258,8 |

- A **20% csomagvesztés nem számít**: az ajánlás lépésenként újraszámolódik, és elveszett üzenetnél a jármű a legutóbbi ajánlást tartja.
- A **2 s késleltetés minden mérőszámon rosszabb az alapesetnél is** (a CO₂ +6% az S0-hoz képest). A naiv vevő 2 s-mal későbbre várja a zöldet, ezért túl lassan gördül, és elpazarolja a zöld elejét. Tanulság: a lámpaüzenetbe időbélyeg kell, és a vevőnek korrigálnia kell a késést.

## Saját GLOSA vs. beépített device.glosa

- A teljes, 6 lámpás folyosón a különbség kisebb, mint a 4 lámpás változatban volt. **Megállásban a beépített kicsit jobb** (v_min 3, 100%: 1,07 vs. 1,17), **várakozásban a saját egyértelműen jobb** (24,6 s vs. 33,0 s). A menetidő azonos.
- Az időveszteség (`timeLoss`) a beépítettnél jóval kisebbnek látszik (kb. 74 s vs. 97 s), de ez **nem összevethető**. A SUMO a saját kívánt sebességhez méri, a beépített eszköz pedig menet közben megemeli a jármű sebességszorzóját (`max-speedfactor`), így a viszonyítási alap is változik. A valódi összevetéshez a menetidőt kell használni, ami azonos.
- Lehetséges okok a megállásbeli különbségre: a beépített eszköz trapéz sebességprofilt használ (lassít, tart, majd még a lámpa előtt visszagyorsít), a sebességszorzót állítja `setSpeed` helyett, és a hatótávot a stopvonaltól méri. A sorhossz-tudatosság nem ez az ok volt: 100%-on nem hozott javulást.

## Hipotézisek (a projektterv alapján)

| Hipotézis | Eredmény |
| --- | --- |
| A megállások száma a penetrációval csökken | ✅ igazolva, monoton (−16% … −56% 100%-on) |
| A menetidő alig változik | ✅ igazolva (−0,3 … −0,9%) |
| A CO₂ érezhetően csökken | ⚠️ csak részben: −1,3% (v_min 5), −3,2% (v_min 3), beépített: −4,2% |
| A felszerelés nélküli járművek is profitálnak | ✅ igazolva: 75%-nál −32% megállás |
| Csúcsforgalomban csökken az előny | ⏳ az S5 (forgalmi terhelés) nem futott |
| (M7) A sorhossz-tudatosság javít | ✅ részben: alacsony és közepes penetráción −6% megállás (a V2X-es autóknál −13%-ig), 100%-on nincs hatás |

## Korlátok

- A lámpaidőzítés a netconvert által generált, nem a valós debreceni. A forgalom szintetikus.
- A V2X geometriai modell (euklideszi hatótáv), hálózati szimulátor nélkül.
- A GLOSA állandó sebességű érkezéssel számol. A sort csak az álló járművek száma × 2 s közelíti.
- 5 seed, egyetlen forgalmi szint. A fő változatok közti különbségek a szórás többszörösei.
