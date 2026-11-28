# V2X / GLOSA zöldhullám – Debrecen

SUMO-forgalomszimuláció Debrecen valós térképén. Útmenti egységek (RSU) sugározzák a lámpák állapotát, a V2X-képes járművek pedig saját GLOSA-algoritmussal (Green Light Optimal Speed Advisory) úgy választanak sebességet, hogy megállás nélkül, zöldre érjenek a kereszteződéshez.

![Demó: egy GLOSA-jármű a Füredi úton](docs/media/demo.gif)

**Mit látsz:** a kék körök az RSU-k 200 m-es hatótávja. A fehér vonal az RSU és a kiszolgált jármű közti kommunikáció. A járművek színe: **zöld** = áthalad vagy gyorsít (zöldre ér oda), **sárga** = GLOSA-lassítás (begördül a következő zöldre), **piros** = meg fog állni, **türkiz** = V2X-es, de nincs ajánlása, **szürke** = nem V2X-es.

**Kutatási kérdés:** mennyivel csökken a megállások száma, a várakozási idő és a CO₂-kibocsátás a V2X-penetráció (0–100%) és a kommunikációs hatótáv függvényében?

**Helyszín:** a Füredi út folyosója a Balmazújvárosi úttól a Hadházi útig (2,1 km, 6 lámpás csomópont, mindegyiknél RSU) és környéke, OpenStreetMap-adatokból.

## Eredmények

Füredi úti folyosó (6 lámpa), 200 m hatótáv, 100% penetráció, 5 seed átlaga ± szórása. Részletek és a többi forgatókönyv: [docs/EREDMENYEK.md](docs/EREDMENYEK.md).

| Változat | Megállás / jármű | Várakozás (s) | Menetidő (s) | CO₂ (g/km) | Zöldre érkezés |
| --- | --- | --- | --- | --- | --- |
| Nincs V2X | 2,67 ± 0,05 | 66,4 ± 0,7 | 254,8 | 247,2 | 58% |
| Saját GLOSA, v_min 5 m/s | 2,23 ± 0,03 (−16%) | 61,0 ± 0,8 (−8%) | 254,0 | 244,0 (−1%) | 66% |
| Saját GLOSA, v_min 3 m/s | 1,17 ± 0,04 (−56%) | 24,6 ± 1,2 (−63%) | 252,5 | 239,3 (−3%) | 81% |
| SUMO device.glosa, v_min 3 m/s | 1,07 ± 0,03 (−60%) | 33,0 ± 0,6 (−50%) | 253,0 | 236,9 (−4%) | 83% |

- A megállások és a várakozás a penetrációval monoton csökken, a menetidő nem változik. A CO₂ csak néhány százalékkal csökken.
- A **felszerelés nélküli autók is profitálnak**: 75%-os penetrációnál 32%-kal ritkábban állnak meg, mert a begördülő V2X-es autó mögött ők is begördülnek.
- A **sorhossz-tudatos** változat (M7) alacsony penetráción a V2X-es autók megállásait további 13%-kal csökkenti.
- 20% csomagvesztés nem számít, **2 s késleltetés viszont minden mérőszámot ront**: a lámpaüzenetbe időbélyeg kell.
- A saját algoritmus várakozásban jobb, megállásban kicsit elmarad a SUMO beépített `device.glosa`-jától.

![Tér–idő diagram: GLOSA nélkül és GLOSA-val](docs/media/fig_ter_ido.png)

![A penetráció hatása](docs/media/fig_penetracio.png)

Az összes ábra: [docs/M6_abrak.md](docs/M6_abrak.md), [docs/M7_sorhossz.md](docs/M7_sorhossz.md).

## Gyorsindítás (Windows + WSL2, Ubuntu)

A projekt a WSL Linux fájlrendszerén legyen (pl. `~/projects`), ne `/mnt/c` alatt. Kell hozzá a `python3-venv` csomag. A SUMO-t a telepítő a PyPI-ról teszi a venv-be, külön SUMO-telepítés nem kell.

```bash
mkdir -p ~/projects && cd ~/projects
git clone https://github.com/Bar0503/V2Xzoldhullam.git
cd V2Xzoldhullam
bash scripts/setup_env.sh          # venv + SUMO 1.28 (eclipse-sumo) + függőségek, pár perc
source .venv/bin/activate          # minden új terminálban

python -m v2x_glosa.runner --gui --penetration 1.0 --v-min 3 --track corridor_EB.20   # GUI-demó (WSLg)
python -m pytest                   # 31 egységteszt
```

## Futtatás

| Parancs | Mit csinál |
| --- | --- |
| `python -m v2x_glosa.runner --gui` | GUI-demó: RSU-körök, kommunikációs vonalak, állapotszínek |
| `python -m v2x_glosa.runner` | ugyanaz fej nélkül, összesítővel |
| `python -m v2x_glosa.runner --record S1 --penetration 1.0` | mérés → `output/S1/p1.00/s42/` (tripinfo, metrics.json, params.yaml) |
| `python experiments/run_batch.py` | a teljes kísérleti mátrix (160 futás, libsumo, párhuzamosan, kb. 3 perc) |
| `python analysis/aggregate.py` | összesítés → `results/summary.csv` |
| `python analysis/plots.py` | az összes ábra → `docs/media/fig_*.png` |
| `python experiments/record_demo.py` | demó-GIF a GUI-ból → `docs/media/demo.gif` |
| `bash scenario/build_network.sh` | a hálózat és a forgalom újraépítése az OSM-ből (a kész fájlok a repóban vannak) |

Fontosabb kapcsolók a runnerhez: `--penetration`, `--range`, `--v-min`, `--queue` (sorhossz-tudatos), `--builtin` (SUMO device.glosa), `--no-glosa`, `--seed`, `--track`. Minden alapérték a `config/default.yaml`-ban van.

## Felépítés

```text
config/        default.yaml (paraméterek), experiments.yaml (kísérleti mátrix)
scenario/      build_network.sh, OSM-adat, hálózat, forgalom, SUMO- és GUI-konfig
v2x_glosa/     runner.py (fő ciklus) · rsu.py · v2x.py (hatótáv, csomagvesztés) · glosa.py (döntés, tiszta Python)
               signal_timing.py (zöld ablakok) · advisor.py (ajánlás alkalmazása) · viz.py (GUI) · metrics.py
               sim.py (TraCI / libsumo kapcsoló) · config.py
experiments/   run_batch.py (párhuzamos mátrix), record_demo.py (GIF)
analysis/      aggregate.py, compare.py, plots.py
tests/         pytest-tesztek (döntés, zöld ablakok, sor, mérőszámok, mátrix)
docs/          mérföldkövenkénti leírások (M0–M7), EREDMENYEK.md, NAPLO.md, ábrák
```

A GLOSA-döntés (`glosa.py`) TraCI nélküli, tiszta függvény: bemenete a stopvonal távolsága, a jármű saját tempója és a zöld ablakok, kimenete az állapot és a célsebesség. Részletes, soronkénti magyarázat: [docs/M3_glosa.md](docs/M3_glosa.md).

## Feltételezések és korlátok

- A lámpaprogramokat a netconvert generálja (fix idejű, 90 s-os ciklus), **nem a valós debreceni időzítések**. Az eredmények a módszert mutatják be, nem a konkrét csomópontokat.
- A forgalom szintetikus: véletlen háttérforgalom és célzott folyosóforgalom (irányonként 400 jármű/óra), fix seed-del.
- A V2X-kommunikáció geometriai modell (euklideszi hatótáv, opcionális csomagvesztés és késleltetés), hálózati szimulátor nélkül.
- A GLOSA állandó sebességű érkezéssel számol. A lámpa előtti sort (opcionálisan) az álló járművek száma × 2 s közelíti.
- Egyetlen forgalmi szint, 5 seed. A csúcsforgalmi forgatókönyv nem készült el.

## Környezet

- Eclipse SUMO 1.28.0 a PyPI-ról (`eclipse-sumo`, `traci`, `sumolib`, `libsumo`)
- Python 3.14 (3.12+), venv; pandas, matplotlib, PyYAML, pytest
- Windows 11 + WSL2 (Ubuntu 26.04), a SUMO-GUI WSLg-n keresztül

A fejlesztés menete: [docs/NAPLO.md](docs/NAPLO.md).

## Licenc és forrás

- A forráskód: [MIT](LICENSE).
- Térképadat: © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/) licenc alatt (a `scenario/osm/` és az abból készült hálózat és poligonok).
