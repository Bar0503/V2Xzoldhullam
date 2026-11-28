# Haladási napló – SUMO V2X/GLOSA Debrecen

A projekt végén ebből kerül fel kézzel az OpenProjectbe: egy mérföldkő = egy feladat (work package), a bejegyzések a megjegyzései, a ráfordított idő időrögzítésként.

Bejegyzés sablonja (minden munkamenet végén egy új blokk a fájl végére):

```
## <ÉÉÉÉ-HH-NN> · <M0–M8> – <mérföldkő neve>
- **Mit csináltunk:** ...
- **Döntések (és miért):** ...
- **Problémák és megoldások:** ...
- **Commitok:** ...
- **Ráfordított idő:** ... óra
- **Állapot:** folyamatban / kész
```

---

## 2026-11-28 · Előkészítés – Témaválasztás és projektterv
- **Mit csináltunk:** 5 projektötletből kiválasztottuk a V2X/GLOSA irányt, elkészült a részletes projektterv és a projektkörnyezet beállítása.
- **Döntések (és miért):** Debrecen valós OSM-térképe (ott tanulunk); saját GLOSA-algoritmus, a beépített device.glosa referenciaként; fix idejű lámpák (a GLOSA kiszámítható váltási időt igényel); dokumentálás menet közben a NAPLO.md-be, a végén OpenProjectbe.
- **Problémák és megoldások:** –
- **Commitok:** –
- **Ráfordított idő:** 3 óra
- **Állapot:** kész

## 2026-11-28 · M0 – Környezet
- **Mit csináltunk:** Felmértük a WSL-környezetet (Ubuntu 26.04 LTS, Python 3.14.4, WSLg működik, apt-os SUMO 1.25.0). Létrehoztuk a repót a Linux oldalon (`~/projects/V2Xzoldhullam`), venv-be telepítettük a SUMO 1.28.0-t pip-pel, megírtuk a `scripts/setup_env.sh` telepítőt és a TraCI hello world-öt (`examples/hello_traci.py`, 100 lépés a beépített `cross` példán). Az ellenőrző lista minden pontja teljesült; a hello world fej nélkül és GUI-val is lefutott, azonos kimenettel.
- **Döntések (és miért):** pip (`eclipse-sumo`) az apt helyett: az Ubuntu 26.04 csak 1.25-öt ad, a pip-pel a verzió a `requirements.txt`-ben rögzített, nem kell sudo, és a `libsumo` cp314 wheel is elérhető. Python 3.14.4 marad a tervezett 3.12 helyett, mert minden szükséges wheel létezik hozzá. A hello world a SUMO beépített `tools/game/cross.sumocfg` példáját használja, mert a pip-es csomagban nincs `docs/` mappa.
- **Problémák és megoldások:** Az `/etc/profile.d/sumo.sh` a `SUMO_HOME`-ot az apt-os 1.25-re állítja, így a venv-ben rossz `tools/` mappa látszott volna. Megoldás: a `setup_env.sh` a venv `activate` szkriptjének végére írja a pip-es SUMO_HOME-ot. A GUI-s futáskor egy ártalmatlan Fontconfig-figyelmeztetés jelenik meg (`reset-dirs`), a működést nem befolyásolja.
- **Commitok:** `c54f9dc` – `M0: környezet (SUMO 1.28 pip/venv, setup szkript, TraCI hello world)`
- **Ráfordított idő:** 2,5 óra
- **Állapot:** kész
