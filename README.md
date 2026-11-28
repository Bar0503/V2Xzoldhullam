# V2X / GLOSA zöldhullám – Debrecen

SUMO-forgalomszimuláció Debrecen valós térképén. Útmenti egységek (RSU) sugározzák a lámpák állapotát, a V2X-képes járművek pedig saját GLOSA-algoritmussal (Green Light Optimal Speed Advisory) úgy választanak sebességet, hogy megállás nélkül, zöldre érjenek a kereszteződéshez.

**Kutatási kérdés:** mennyivel csökken a megállások száma, a várakozási idő és a CO₂-kibocsátás a V2X-penetráció (0–100%) és a kommunikációs hatótáv függvényében?

**Helyszín:** a Füredi út folyosója a Balmazújvárosi úttól a Hadházi útig (2,1 km, 6 lámpás csomópont, mindegyiknél RSU) és környéke, OpenStreetMap-adatokból.

![Tér–idő diagram: GLOSA nélkül és GLOSA-val](docs/media/fig_ter_ido.png)

## Állapot

| Mérföldkő | Állapot |
| --- | --- |
| M0 – Környezet | kész |
| M1 – Debreceni hálózat | kész |
| M2 – RSU-k és hatótáv | kész |
| M3 – GLOSA | kész |
| M4 – Mérés | kész |
| M5 – Kísérletfuttató | kész |
| M6 – Eredményábrák | kész |
| M7 – Sorhossz-tudatos GLOSA | kész |
| M8 – Csomagolás | következik |

Részletek: [docs/M0_kornyezet.md](docs/M0_kornyezet.md), [docs/M1_halozat.md](docs/M1_halozat.md), [docs/M2_rsu.md](docs/M2_rsu.md), [docs/M3_glosa.md](docs/M3_glosa.md), [docs/M4_meres.md](docs/M4_meres.md), [docs/M5_kiserletek.md](docs/M5_kiserletek.md), [docs/M6_abrak.md](docs/M6_abrak.md), [docs/M7_sorhossz.md](docs/M7_sorhossz.md), haladási napló: [docs/NAPLO.md](docs/NAPLO.md).

## Eredmények

Füredi úti folyosó (6 lámpa), 200 m hatótáv, 100% penetráció, 5 seed átlaga ± szórása. Részletek és a többi forgatókönyv: [docs/EREDMENYEK.md](docs/EREDMENYEK.md).

| Változat | Megállás / jármű | Várakozás (s) | Menetidő (s) | CO₂ (g/km) | Zöldre érkezés |
| --- | --- | --- | --- | --- | --- |
| Nincs V2X | 2,67 ± 0,05 | 66,4 ± 0,7 | 254,8 | 247,2 | 58% |
| Saját GLOSA, v_min 5 m/s | 2,23 ± 0,03 (−16%) | 61,0 ± 0,8 (−8%) | 254,0 | 244,0 (−1%) | 66% |
| Saját GLOSA, v_min 3 m/s | 1,17 ± 0,04 (−56%) | 24,6 ± 1,2 (−63%) | 252,5 | 239,3 (−3%) | 81% |
| SUMO device.glosa, v_min 3 m/s | 1,07 ± 0,03 (−60%) | 33,0 ± 0,6 (−50%) | 253,0 | 236,9 (−4%) | 83% |

A megállások és a várakozás a penetrációval monoton csökken, a menetidő nem változik, a CO₂ csak néhány százalékkal csökken. A felszerelés nélküli autók is profitálnak (75%-nál −32% megállás). A sorhossz-tudatos változat alacsony penetráción a V2X-es autók megállásait további 13%-kal csökkenti. 20% csomagvesztés nem számít, 2 s késleltetés viszont minden mérőszámot ront.

![A penetráció hatása](docs/media/fig_penetracio.png)

Az összes ábra: [docs/M6_abrak.md](docs/M6_abrak.md) · újragenerálás: `python analysis/plots.py`

![RSU-k a Füredi úton](docs/media/m2_rsu_zoom.png)

## Telepítés (Windows + WSL2, Ubuntu)

A projekt a WSL Linux fájlrendszerén legyen (pl. `~/projects`), ne `/mnt/c` alatt.

```bash
mkdir -p ~/projects && cd ~/projects
git clone https://github.com/Bar0503/V2Xzoldhullam.git
cd V2Xzoldhullam
bash scripts/setup_env.sh      # venv + SUMO 1.28 (eclipse-sumo) + függőségek
source .venv/bin/activate
```

## Futtatás

```bash
bash scenario/build_network.sh            # hálózat + forgalom újraépítése (opcionális, a kész fájlok a repóban vannak)
python -m v2x_glosa.runner --gui --penetration 1.0 --track corridor_EB.2   # GLOSA-demó követett járművel
python -m v2x_glosa.runner --gui          # V2X GUI-demó (RSU-körök, kommunikációs vonalak)
python -m v2x_glosa.runner                # ugyanez fej nélkül
python -m v2x_glosa.runner --record S1 --penetration 1.0   # mérés → output/S1/p1.00/s42/
python analysis/compare.py output/S0/p0.00/s42 output/S1/p1.00/s42   # összevetés
python experiments/run_batch.py           # a teljes kísérleti mátrix (120 futás, libsumo, párhuzamos)
python analysis/aggregate.py              # → results/summary.csv
python -m pytest                          # egységtesztek
sumo-gui -c scenario/debrecen.sumocfg     # csak a forgalom, V2X nélkül
```

## Feltételezések és korlátok

- A lámpaprogramokat a netconvert generálja (fix idejű, 90 s-os ciklus), **nem a valós debreceni időzítések**. Az eredmények a módszert mutatják be, nem a konkrét csomópontokat.
- A forgalom szintetikus: véletlen háttérforgalom és célzott folyosóforgalom, fix seed-del.
- A V2X-kommunikáció geometriai modell (euklideszi hatótáv), hálózati szimulátor nélkül.
- A GLOSA állandó sebességű érkezéssel számol; a lámpa előtti sort (opcionálisan, `--queue`) az álló járművek száma × 2 s közelíti.

## Környezet

- Eclipse SUMO 1.28.0 a PyPI-ról (`eclipse-sumo`), `traci`, `sumolib`, `libsumo`
- Python 3.14, venv; pandas, matplotlib, PyYAML
- A SUMO-GUI WSLg-n keresztül fut

## Forrás

Térképadat: © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/) licenc alatt.
