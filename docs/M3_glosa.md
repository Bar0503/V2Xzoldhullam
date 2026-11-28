# M3 – GLOSA

Dátum: 2026-11-28

> **Megjegyzés:** az „Első eredmények” táblázat egyetlen seed eredménye a régi, 4 lámpás folyosón, az M5-ös RSU-javítás előtt. A végleges, 5 seed-es számok: [EREDMENYEK.md](EREDMENYEK.md). A döntési logika leírása változatlanul érvényes. Az M7 óta opcionálisan sorhossz-tudatos is (`apply_queue`), lásd [M7_sorhossz.md](M7_sorhossz.md).

| 1. Lassít (sárga) | 2. Begördül | 3. Zöldben áthalad |
| --- | --- | --- |
| ![](media/m3_glosa_1.png) | ![](media/m3_glosa_2.png) | ![](media/m3_glosa_3.png) |

A követett jármű (`corridor_EB.2`, 100% penetráció) az RSU hatótávjába érve sárga lesz: piros a lámpa, ezért a GLOSA lassítást ajánl. 8 m/s körüli sebességgel gördül a stopvonal felé, és a zöld elején, megállás nélkül halad át (az utolsó képen a stopvonal zöld).

## Futtatás

```bash
python -m v2x_glosa.runner --gui --penetration 1.0 --track corridor_EB.2   # demó, követett járművel
python -m v2x_glosa.runner                                                 # fej nélkül, összesítővel
python -m v2x_glosa.runner --no-glosa                                      # csak V2X-lefedettség
python -m pytest                                                           # 19 teszt
```

A GUI-ban egy járműre jobb klikk → *Show Parameter*: `glosa.state`, `glosa.target_kmh`, `glosa.green_window_s`.

## Felépítés

| Fájl | Feladat | TraCI? |
| --- | --- | --- |
| `v2x_glosa/glosa.py` | a döntés: állapot + célsebesség | nem |
| `v2x_glosa/signal_timing.py` | `green_windows`: lámpaprogram → zöld ablakok; `SignalTiming`: a program kiolvasása | csak az osztály |
| `v2x_glosa/advisor.py` | ki kap ajánlást, ennek alkalmazása (`setSpeed`), majd a vezérlés visszaadása | igen |
| `v2x_glosa/viz.py` | színek: zöld = áthalad/gyorsít, sárga = lassít, piros = megáll, türkiz = nincs ajánlás | igen |

A sorrend lépésenként (`runner.py`): léptetés → felszerelés → hatótáv (context subscription) → legközelebbi RSU → **GLOSA-ajánlás** → rajzolás.

## A döntés, részletesen (védéshez)

### A modell

A jármű a stopvonalig hátralévő `d` utat állandó `u` sebességgel teszi meg, tehát `d / u` másodperc múlva ér oda. Egy `[start, end]` zöld ablakba akkor ér be, ha

```text
start ≤ d / u ≤ end   ⇔   d / end ≤ u ≤ d / start
```

Ezt a sávot metsszük az ajánlható `[v_min, v_max]` tartománnyal. Ha a metszet nem üres, az ablak elérhető.

### `speed_band(d, window, v_min, v_max)`

```python
hi = v_max if window.start <= 0 else min(v_max, d / window.start)
lo = max(v_min, d / window.end) if window.end > 0 else math.inf
```

- `hi`: a leggyorsabb sebesség, amivel még nem érünk oda a zöld előtt. Ha most is zöld van (`start = 0`), akkor nincs ilyen korlát, csak `v_max`.
- `lo`: a leglassabb sebesség, amivel még a zöld vége előtt odaérünk, de legalább `v_min`. Lezárult ablakra (`end = 0`) végtelen, így az biztosan elérhetetlen.

### `decide(d, desired_speed, v_min, v_max, windows)`

```python
desired_speed = min(desired_speed, v_max)
for window in windows:
    lo, hi = speed_band(d, window, v_min, v_max)
    if lo > hi:
        continue
    if lo <= desired_speed <= hi:
        return Advice(PASS, None, window)
    if desired_speed > hi:
        return Advice(SLOW_DOWN, hi, window)
    return Advice(ACCELERATE, hi, window)
return Advice(STOP, None, None)
```

Soronként:

1. `desired_speed`: amivel a jármű magától menne (sávhatár × a jármű saját sebességszorzója). Felülről `v_max`-szal vágjuk, különben egy „sietős” sofőr (szorzó > 1,1) mindig „lassít” állapotba kerülne, pedig zöldben ér oda. Ezt a hibát a próbafuttatás mutatta meg, teszt is van rá.
2. Az ablakokat időrendben nézzük, így az első elérhető ablak a legkorábbi érkezést jelenti.
3. `lo > hi`: ez az ablak nem érhető el. Például a mostani zöld 3 s múlva véget ér, de 200 m-ről `v_max`-szal sem érünk oda. Ilyenkor a következő ablakot nézzük (a terv 3. szabálya).
4. Ha a saját tempó a sávban van, **áthalad**: nincs parancs, a SUMO vezet (a terv 1. szabálya).
5. Ha a saját tempó túl gyors, **lassít** `hi`-re, vagyis pont a zöld elejére ér oda. Ez a leggyorsabb lehetőség, amivel még nem kell megállni (a terv 3. szabálya: `v_cél = min(v_max, max(v_min, d / t_zöld))`).
6. Ha túl lassú, **gyorsít** `hi`-re, ami legfeljebb `v_max` (a terv 2. szabálya).
7. Ha egyik ablak sem érhető el `v_min` fölött, **megáll**: nincs ajánlás, a SUMO normálisan megállítja a pirosnál (a terv 4. szabálya).

Miért a saját tempóhoz (`desired_speed`), és nem a pillanatnyi sebességhez hasonlítunk? Ha a pillanatnyi sebességhez mérnénk, a lassított jármű a következő lépésben már „a sávban” lenne. Akkor visszaadnánk a vezérlést, a jármű újra felgyorsulna, és lépésenként oszcillálna. A saját tempóhoz mért döntés nem függ attól, hogy éppen mi vezéreljük-e.

### `green_windows(phase_states, durations, current_phase, remaining_s, link_index, horizon_s)`

Az aktuális fázis hátralévő idejétől indulva fázisról fázisra lépked előre (ciklikusan), és figyeli, hogy a jármű sávjához tartozó karakter (`link_index`) `G`/`g` (zöld) vagy sem. A zöldbe váltásnál nyit, a zöldből váltásnál zár egy ablakot. A **sárgát nem zöldnek** vesszük (óvatos). A horizont (alapból 2 ciklus = 180 s) végén nyitva maradt ablak vége a horizont.

### Ki kap ajánlást? (`advisor.py`)

- Csak a kiszolgált V2X-es jármű, és csak akkor, ha a `getNextTLS` szerinti **következő lámpája a kiszolgáló RSU lámpája**: az RSU csak a saját csomópontjáról sugároz.
- `getNextTLS` adja a link-indexet és a stopvonal távolságát. `v_max = sávhatár × 1,1`, `v_min = 5 m/s` (mint a beépített `device.glosa` alapértékei).
- Alkalmazás: `traci.vehicle.setSpeed(cél)`. A SUMO közben is tartja a követési távolságot és a gyorsulási határokat, tehát nem ütközik és nem fékez irreálisan. Új parancsot csak akkor küldünk, ha a cél legalább 0,1 m/s-ot változott. Ha nincs ajánlás (áthalad vagy megáll, elhagyta a kört, átment a lámpán), `setSpeed(-1)`: a vezérlés visszakerül a SUMO-hoz.

## Első eredmények (Füredi úti folyosó, 400 jármű, seed 42)

| Változat | Megállás / jármű | Várakozás (s) | Menetidő (s) | CO₂ (g/km) |
| --- | --- | --- | --- | --- |
| 0% V2X (alapeset) | 2,44 | 63,4 | 218,4 | 253 |
| 50%, 200 m, v_min = 5 | 2,37 | 60,7 | 218,0 | 252 |
| 100%, 200 m, v_min = 5 | 2,23 | 58,5 | 217,9 | 251 |
| 100%, 200 m, **v_min = 3** | **1,60** | **38,5** | 216,7 | 247 |
| 100%, 300 m, v_min = 3 | 1,40 | 33,1 | 216,9 | 245 |

**Tanulság:** a szűk keresztmetszet a `v_min`. 200 m-ről egy 40 s-os pirost 5 m/s-mal nem lehet „kivárni” (200 / 40 = 5 m/s, ez a határ), így az ajánlás többnyire „megáll” lesz. 3 m/s-mal a megállások harmada eltűnik, a menetidő nem nő. A `v_min` és a hatótáv ezért jó kísérleti dimenzió lesz az M5-ben. A konfigban egyelőre a terv szerinti 5 m/s maradt, ez összevethető a beépített `device.glosa`-val. Ezek egyetlen seed eredményei, a szórást az M5 adja.

## Korlátok (README-be is)

- Állandó sebességű érkezési modell: a gyorsítás és lassítás idejével nem számol (a `setSpeed` a SUMO gyorsulási határai szerint áll be).
- A lámpa előtti sort nem veszi figyelembe (a terv 5. szabálya, bővítés): a zöld elejére érkező jármű a még el nem oszlott sor mögött megállhat.
- Az ajánlás minden lépésben újraszámolódik (zárt hurok), ez a modellhibák egy részét menet közben korrigálja.
