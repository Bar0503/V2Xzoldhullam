# V2X / GLOSA zöldhullám – Debrecen

SUMO-forgalomszimuláció Debrecen valós térképén. Útmenti egységek (RSU) sugározzák a lámpák állapotát, a V2X-képes járművek pedig saját GLOSA-algoritmussal (Green Light Optimal Speed Advisory) úgy választanak sebességet, hogy megállás nélkül, zöldre érjenek a kereszteződéshez.

**Kutatási kérdés:** mennyivel csökken a megállások száma, a várakozási idő és a CO₂-kibocsátás a V2X-penetráció (0–100%) és a kommunikációs hatótáv függvényében?

**Helyszín:** a Füredi út folyosója (kb. 1,8 km; a mért járművek 4 lámpás csomóponton haladnak át, RSU mind a 6 Füredi úti lámpánál áll) és környéke, OpenStreetMap-adatokból.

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
| M7 – Látványos extra | következik |

Részletek: [docs/M0_kornyezet.md](docs/M0_kornyezet.md), [docs/M1_halozat.md](docs/M1_halozat.md), [docs/M2_rsu.md](docs/M2_rsu.md), [docs/M3_glosa.md](docs/M3_glosa.md), [docs/M4_meres.md](docs/M4_meres.md), [docs/M5_kiserletek.md](docs/M5_kiserletek.md), haladási napló: [docs/NAPLO.md](docs/NAPLO.md).

## Eredmények

Füredi úti folyosó, 200 m hatótáv, 5 seed átlaga ± szórása. Részletek és a többi forgatókönyv: [docs/EREDMENYEK.md](docs/EREDMENYEK.md).

| Változat | Megállás / jármű | Várakozás (s) | Menetidő (s) | CO₂ (g/km) | Zöldre érkezés |
| --- | --- | --- | --- | --- | --- |
| Nincs V2X | 2,47 ± 0,03 | 62,9 ± 0,7 | 219,4 | 252,3 | 40% |
| Saját GLOSA, 100%, v_min 5 m/s | 1,99 ± 0,03 (−19%) | 53,5 ± 0,4 (−15%) | 218,4 | 248,1 (−2%) | 52% |
| Saját GLOSA, 100%, v_min 3 m/s | 1,06 ± 0,03 (−57%) | 19,1 ± 0,5 (−70%) | 217,6 | 242,6 (−4%) | 75% |
| SUMO device.glosa, 100%, v_min 3 m/s | 0,70 ± 0,04 (−72%) | 24,0 ± 1,3 (−62%) | 217,8 | 239,6 (−5%) | 84% |

A megállások és a várakozás a penetrációval monoton csökken, a menetidő nem változik, a CO₂ csak néhány százalékkal csökken. A felszerelés nélküli autók is profitálnak (75%-nál −28% megállás). 20% csomagvesztés gyakorlatilag nem számít, 2 s késleltetés viszont rontja a menetidőt és a CO₂-t.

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
- A GLOSA állandó sebességű érkezéssel számol, és (egyelőre) nem veszi figyelembe a lámpa előtti sort.

## Környezet

- Eclipse SUMO 1.28.0 a PyPI-ról (`eclipse-sumo`), `traci`, `sumolib`, `libsumo`
- Python 3.14, venv; pandas, matplotlib, PyYAML
- A SUMO-GUI WSLg-n keresztül fut

## Forrás

Térképadat: © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/) licenc alatt.
