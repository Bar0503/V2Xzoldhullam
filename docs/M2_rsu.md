# M2 – RSU-k és hatótáv

Dátum: 2026-11-28

> **Későbbi módosítás (M5):** átfedő köröknél a kiszolgáló RSU már nem egyszerűen a legközelebbi, hanem a jármű következő lámpájához tartozó RSU, ha a jármű annak a körében van (`assign_serving`). Ez az M2-ben még a legközelebbi volt (`assign_to_nearest`). Lásd [M5_kiserletek.md](M5_kiserletek.md).

![Áttekintés: 6 RSU a Füredi úton](media/m2_overview.png)
![Egy RSU közelről: zöld = kiszolgált V2X-es jármű, szürke = nem V2X, fehér vonal = kommunikáció](media/m2_rsu_zoom.png)

## Futtatás

```bash
# WSL terminál, aktivált venv, a repó gyökeréből
python -m v2x_glosa.runner --gui                          # GUI-demó (50% penetráció, 200 m)
python -m v2x_glosa.runner                                # ugyanez fej nélkül, összesítővel
python -m v2x_glosa.runner --gui --penetration 1.0 --range 300
python -m pytest                                          # egységtesztek
```

## Felépítés

| Fájl | Feladat |
| --- | --- |
| `config/default.yaml` | minden paraméter: hatótáv, penetráció, seed, színek, rétegek |
| `v2x_glosa/config.py` | YAML → megváltoztathatatlan dataclass-ok, értékhatár-ellenőrzéssel |
| `v2x_glosa/rsu.py` | RSU-k elhelyezése a sumolib-bel (TraCI nélkül): lámpánként egy, a vezérelt csomópontok középpontjában; `scope: corridor` esetén csak ott, ahová a Füredi út befut |
| `v2x_glosa/v2x.py` | felszerelés (seed-elt véletlen, `setType`), hatótáv-felismerés context subscription-nel, legközelebbi RSU kiválasztása, állapotok |
| `v2x_glosa/viz.py` | körök, vonalak, járműszínek; csak változáskor küld TraCI-parancsot |
| `v2x_glosa/runner.py` | a fő ciklus; `--gui` nélkül ugyanaz a logika rajzolás nélkül |
| `tests/` | 9 pytest-teszt a tiszta függvényekre és az elhelyezésre a valódi hálózaton |

## Döntések és indoklásuk

- **RSU-k csak a Füredi út 6 lámpájánál** (Barni jóváhagyásával). Ott mérünk, és a GUI áttekinthető marad. A `rsu.scope: all` mind a 27 lámpára tesz RSU-t.
- **Context subscription egy láthatatlan POI-ra.** A SUMO lépésenként maga adja vissza a kör belsejében lévő járműveket és a pozíciójukat. A „minden jármű pozíciója minden lépésben” megoldás helyett ez RSU-nként egyetlen válasz. A csomópont-alapú subscription itt nem működne jól, mert 3 lámpa azonosítója nem egyezik egy csomópontéval (összevont lámpák).
- **Felszereltség induláskor, Pythonból.** A `vtypes.add.xml` eloszlása 0%-on marad, a penetrációt a runner állítja be saját `random.Random(seed)` példánnyal. Így a penetráció egy szám a konfigban vagy a parancssorban, és azonos seed mellett ugyanazok a járművek lesznek V2X-esek.
- **Átfedésnél a legközelebbi RSU szolgál ki** (`assign_to_nearest`). A Füredi úton a körök 250–650 m-es közöknél részben átfedik egymást.
- **Rétegek:** a körök az utak alatt vannak (0-s réteg), különben eltakarnák a járműveket. A vonalak az utak fölött vannak (10-es réteg).

## Ellenőrzés

| Futás | Eredmény |
| --- | --- |
| `pytest` | 9/9 zöld |
| fej nélkül, 50%, 200 m | 2400 lépés, 634 V2X-es jármű, egyszerre legfeljebb 48 kiszolgált, átlagosan 26,5 / lépés |
| fej nélkül, 0% | 0 V2X-es jármű (a felszerelés kikapcsolható) |
| GUI, 100% | a körök kirajzolódnak, a belépő autók zöldre váltanak, a vonalak lépésenként követik őket (képernyőképek fent) |

## Mit kell látnod a GUI-ban

A 6 kék kör a Füredi úton akkor élénkül meg, ha van benne kiszolgált autó. A szürke autók nem V2X-esek. A türkiz autók V2X-esek, de nincsenek hatótávon belül. A zöld autók kiszolgáltak, és fehér vonal köti őket az RSU-hoz. Jobb klikk egy körre: a típusmezőben az RSU neve látszik (`RSU-1` … `RSU-6`).
