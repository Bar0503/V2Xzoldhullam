#!/usr/bin/env bash
# A debreceni hálózat és forgalom reprodukálható építése.
# Futtatás: WSL terminál, aktivált venv, a repó gyökeréből:  bash scenario/build_network.sh
#   OSM → netconvert → polyconvert → randomTrips (háttérforgalom) → folyosó-flow-k (Füredi út)
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
: "${SUMO_HOME:?A SUMO_HOME nincs beállítva: source .venv/bin/activate}"

# --- Paraméterek -------------------------------------------------------------
BBOX="21.5990,47.5300,21.6300,47.5500"   # nyugat,dél,kelet,észak (WGS84)
PREFIX="boszormenyi"
OSM_FILE="osm/${PREFIX}_bbox.osm.xml.gz"
CORRIDOR_STREET="Füredi út"
SEED=42
END_S=1800                # forgalomgenerálás vége (30 perc)
BG_PERIOD_S=2.0           # háttérforgalom: átlagosan ennyi másodpercenként egy új jármű
BG_FRINGE_FACTOR=10       # a háttérforgalom inkább a hálózat széléről induljon / ott érjen véget
CORRIDOR_VEH_PER_H=400    # folyosó-flow irányonként

# --- 1. OSM-adat (csak ha még nincs a repóban) ----------------------------------
if [[ ! -f "$OSM_FILE" ]]; then
    mkdir -p osm
    python "$SUMO_HOME/tools/osmGet.py" --bbox "$BBOX" --prefix "$PREFIX" --output-dir osm
    gzip -9 "osm/${PREFIX}_bbox.osm.xml"
fi

# --- 2. Hálózat ----------------------------------------------------------------
netconvert -c netconvert.netccfg

# --- 3. Poligonok (épületek, zöldterületek) -------------------------------------
polyconvert --net-file debrecen.net.xml --osm-files "$OSM_FILE" \
    --type-file "$SUMO_HOME/data/typemap/osmPolyconvert.typ.xml" \
    --prune.in-net true -o debrecen.poly.xml

# --- 4. Háttérforgalom -----------------------------------------------------------
python "$SUMO_HOME/tools/randomTrips.py" -n debrecen.net.xml -a vtypes.add.xml \
    --seed "$SEED" --end "$END_S" --period "$BG_PERIOD_S" --fringe-factor "$BG_FRINGE_FACTOR" \
    --trip-attributes 'type="mixed" departLane="best"' \
    --prefix bg --validate -o background.rou.xml
# A --validate a duarouterrel ellenőriz, és mellékesen a teljes útvonalakat is kiírja
# (routes.rou.xml). Nekünk az ellenőrzött trip-fájl kell, az útvonalat a SUMO számolja.
rm -f routes.rou.xml

# --- 5. Folyosó-flow-k -----------------------------------------------------------
python make_corridor_flows.py --net debrecen.net.xml --street "$CORRIDOR_STREET" \
    --end "$END_S" --vehs-per-hour "$CORRIDOR_VEH_PER_H" -o corridor.rou.xml \
    --edges-output corridor_edges.txt

echo "Kész: scenario/debrecen.sumocfg"
