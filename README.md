# V2X / GLOSA zöldhullám – Debrecen

SUMO-forgalomszimuláció Debrecen valós térképén. Útmenti egységek (RSU) sugározzák a lámpák állapotát, a V2X-képes járművek pedig saját GLOSA-algoritmussal (Green Light Optimal Speed Advisory) úgy választanak sebességet, hogy megállás nélkül, zöldre érjenek a kereszteződéshez.

**Kutatási kérdés:** mennyivel csökken a megállások száma, a várakozási idő és a CO₂-kibocsátás a V2X-penetráció (0–100%) és a kommunikációs hatótáv függvényében?

**Helyszín:** a Füredi út folyosója (kb. 1,8 km, 6 lámpás csomópont) és környéke, OpenStreetMap-adatokból.

## Állapot

| Mérföldkő | Állapot |
| --- | --- |
| M0 – Környezet | kész |
| M1 – Debreceni hálózat | kész |
| M2 – RSU-k és hatótáv | kész |
| M3 – GLOSA | kész |
| M4 – Mérés | következik |

Részletek: [docs/M0_kornyezet.md](docs/M0_kornyezet.md), [docs/M1_halozat.md](docs/M1_halozat.md), [docs/M2_rsu.md](docs/M2_rsu.md), [docs/M3_glosa.md](docs/M3_glosa.md), haladási napló: [docs/NAPLO.md](docs/NAPLO.md).

**Első eredmény** (100% V2X, 200 m, v_min = 3 m/s, egy seed): a megállások száma a folyosón 2,44-ről 1,60-ra csökken járművenként, a várakozás 63 s-ról 39 s-ra, a menetidő változatlan.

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
