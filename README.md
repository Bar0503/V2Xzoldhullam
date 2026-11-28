# V2X / GLOSA zöldhullám – Debrecen

SUMO-forgalomszimuláció Debrecen valós térképén. Útmenti egységek (RSU) sugározzák a lámpák állapotát, a V2X-képes járművek pedig saját GLOSA-algoritmussal (Green Light Optimal Speed Advisory) úgy választanak sebességet, hogy megállás nélkül, zöldre érjenek a kereszteződéshez.

**Kutatási kérdés:** mennyivel csökken a megállások száma, a várakozási idő és a CO₂-kibocsátás a V2X-penetráció (0–100%) és a kommunikációs hatótáv függvényében?

**Helyszín:** a Füredi út folyosója (kb. 1,8 km, 6 lámpás csomópont) és környéke, OpenStreetMap-adatokból.

## Állapot

| Mérföldkő | Állapot |
| --- | --- |
| M0 – Környezet | kész |
| M1 – Debreceni hálózat | kész |
| M2 – RSU-k és hatótáv | következik |

Részletek: [docs/M0_kornyezet.md](docs/M0_kornyezet.md), [docs/M1_halozat.md](docs/M1_halozat.md), haladási napló: [docs/NAPLO.md](docs/NAPLO.md).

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
sumo-gui -c scenario/debrecen.sumocfg     # GUI-demó
sumo -c scenario/debrecen.sumocfg         # fej nélküli futás
python examples/hello_traci.py --gui      # TraCI hello world
```

## Feltételezések és korlátok

- A lámpaprogramokat a netconvert generálja (fix idejű, 90 s-os ciklus), **nem a valós debreceni időzítések**. Az eredmények a módszert mutatják be, nem a konkrét csomópontokat.
- A forgalom szintetikus: véletlen háttérforgalom és célzott folyosóforgalom, fix seed-del.

## Környezet

- Eclipse SUMO 1.28.0 a PyPI-ról (`eclipse-sumo`), `traci`, `sumolib`, `libsumo`
- Python 3.14, venv; pandas, matplotlib, PyYAML
- A SUMO-GUI WSLg-n keresztül fut

## Forrás

Térképadat: © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/) licenc alatt.
