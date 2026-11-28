# M4 – Mérés

Dátum: 2026-11-28

> **Későbbi módosítások:** (1) Az M5 óta a gyorsulás szórását a TraCI-ból (`getAcceleration`) számoljuk, nem az FCD-ből. Az FCD kapcsolható (`--no-fcd`), és csak a tér–idő ábrához kell. A gyűjtő osztály neve `CorridorCollector`. (2) Az alábbi számok egyetlen seed eredményei a régi, 4 lámpás folyosón. A végleges számok: [EREDMENYEK.md](EREDMENYEK.md).

## Első hivatalos számok (Füredi úti folyosó, 400 jármű, seed 42, 200 m hatótáv)

| Futás | Megállás / jármű | Várakozás (s) | Menetidő (s) | Időveszteség (s) | CO₂ (g/km) | Üzemanyag (l/100 km) | Gyorsulás szórása (m/s²) | Zöldre érkezés |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S0: 0% V2X | 2,44 | 63,4 | 218,4 | 90,1 | 253 | 11,06 | 1,043 | 40% |
| 50% GLOSA, v_min 5 | 2,37 (−3%) | 60,7 (−4%) | 218,0 | 89,7 | 252 (−1%) | 11,00 | 1,036 | 42% |
| 100% GLOSA, v_min 5 | 2,23 (−9%) | 58,5 (−8%) | 217,9 | 89,6 | 251 (−1%) | 10,96 | 1,027 | 46% |
| **100% GLOSA, v_min 3** | **1,60 (−34%)** | **38,5 (−39%)** | 216,7 (−1%) | 88,4 (−2%) | 247 (−2%) | 10,78 (−2%) | 1,000 (−4%) | **61%** |

**Értelmezés:**

- A GLOSA a megállásokat és a várakozást csökkenti érdemben, a menetidőt nem rontja. Ez igazolja a terv „a menetidő alig változik” hipotézisét.
- A CO₂ csak 1–2%-kal csökken, kevésbé „érezhetően”, mint amit a terv hipotézise várt. Valószínű ok: a folyosó lámpái közötti gyorsítások és a háttérforgalom sorai továbbra is dominálnak, és a HBEFA-modellben a lassú, egyenletes gurulás sem ingyenes. Ezt az M5-ben több seed-del és penetrációval kell megerősíteni.
- A `v_min` a legerősebb paraméter: 3 m/s-mal a zöldre érkezés aránya 40%-ról 61%-ra nő.
- Ezek egyetlen seed eredményei. A szórást az M5 kötegelt futtatása adja (5 seed).

## Futtatás

```bash
# WSL terminál, aktivált venv, a repó gyökeréből
python -m v2x_glosa.runner --record S0 --penetration 0.0
python -m v2x_glosa.runner --record S1 --penetration 1.0
python -m v2x_glosa.runner --record S1_vmin3 --penetration 1.0 --v-min 3
python analysis/compare.py output/S0/p0.00/s42 output/S1/p1.00/s42 output/S1_vmin3/p1.00/s42
```

Egy futás kb. 10–35 s fej nélkül. Minden futás saját mappába kerül:

```text
output/<forgatókönyv>/p<penetráció>/s<seed>/
├── params.yaml     # a ténylegesen használt teljes konfiguráció (reprodukálhatóság)
├── tripinfo.xml    # SUMO: járművenkénti összesítő + emissziók
├── fcd.xml         # SUMO: pozíció/sebesség/gyorsulás lépésenként, csak a folyosó élein (M6: tér–idő diagram)
└── metrics.json    # a folyosó mérőszámai
```

## Mérőszámok és definícióik

| Mérőszám | Definíció | Forrás |
| --- | --- | --- |
| Megállás / jármű | álló helyzetbe (< 0,1 m/s) kerülések száma (`waitingCount`) | tripinfo |
| Várakozás | álló helyzetben töltött idő (`waitingTime`) | tripinfo |
| Menetidő, időveszteség | `duration`; `timeLoss` = a szabad áramláshoz képesti késés | tripinfo |
| CO₂ (g/km) | `CO2_abs` (mg) / 1000 / útvonalhossz (km), HBEFA-modell | tripinfo + `--device.emissions.probability 1` |
| Üzemanyag (l/100 km) | `fuel_abs` (mg) / 1000 / 742 g/l / km × 100 (benzin) | tripinfo |
| Gyorsulás szórása | járművenként a gyorsulás szórása a folyosón, ezek átlaga (kisebb = egyenletesebb) | FCD (`--fcd-output.acceleration`, szűrve a `scenario/corridor_edges.txt` éleire) |
| Zöldre érkezés | a folyosó 6 lámpáján való áthaladások hány %-ában **nem állt meg** a jármű a lámpa előtti 150 m-en | saját (`PassageTracker`) |

A mérés csak a **folyosó járműveire** vonatkozik (`corridor_EB.*`, `corridor_WB.*`, a Füredi út teljes hosszán végigmenő flow-k), így a hálózat szélén zajló háttérforgalom nem torzít. A háttérforgalom attól még befolyásolja őket (sorok, kanyarodók).

### A `PassageTracker` (védéshez)

Tiszta állapotgép, járművenként egy `(következő lámpa, megállt-e már)` párt tárol. Lépésenként megkapja a `getNextTLS` első elemét, a távolságot és a sebességet.

1. Ha a következő lámpa megváltozott, és az előző folyosói lámpa volt, akkor a jármű **áthaladt** rajta. Ilyenkor kiad egy `Passage(jármű, lámpa, megállt)` rekordot, és nullázza a „megállt” jelzőt.
2. Ha a jármű egy folyosói lámpa előtt `approach_m` (150 m) távolságon belül áll (< 0,1 m/s), a „megállt” jelző igaz lesz.
3. Célba érkezéskor a félbemaradt közelítést eldobjuk (`forget`).

A „zöldre érkezés” így viselkedési definíció: nem az számít, mi volt a lámpa színe a stopvonalnál (a pirosnál megálló autó is zöldben megy át), hanem hogy meg kellett-e állni. A 150 m kizárja a lámpától távoli, más okból (pl. sor vége) történő megállásokat. Ez kompromisszum, és a konfigban állítható.

## Megfigyelések

- 100% GLOSA mellett 3 vészfékezés történt (0%-nál 1), mindegyik ugyanannak az összevont csomópontnak (`cluster_11392612722_…`) egy belső sávján, háttérjárművel. Valószínűleg egy lassító V2X-es autó mögé ráforduló jármű okozza. Ütközés nem volt. Az M5-ben figyeljük, nő-e a penetrációval.
- Az FCD futásonként kb. 19 MB (szűrve). Az M5 50+ futásánál ezért kapcsolhatóvá tesszük, és csak a tér–idő ábrához szükséges futásokban kérjük.
