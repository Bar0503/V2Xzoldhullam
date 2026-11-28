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

## 2026-11-28 · M1 – Debreceni hálózat (próbaimport)
- **Mit csináltunk:** Három jelölt területet töltöttünk le `osmGet.py`-jal (belváros a Petőfi tér és a Kálvin tér között, Böszörményi út környéke, Egyetem sugárút), és ugyanazokkal a netconvert-opciókkal hálózatot építettünk belőlük (`--junctions.join`, `--tls.guess-signals`, `--tls.discard-simple`, `--tls.join`, `--tls.default-type static`, csak személyautós élek). Megszámoltuk a lámpákat, és megmértük, milyen sűrűn követik egymást a fő tengely mentén. A két jobb jelöltön 30 perces véletlen forgalommal (randomTrips, seed 42) teszteltünk. Az ábra: `docs/media/m1_probaimport.png`.
- **Eredmények:** belváros: 34 lámpa, de nincs összefüggő folyosó (a Piac utca kb. 500 m, 3 lámpa). Böszörményi út környéke: 27 lámpa, két egyenes, kb. 1,5–1,6 km-es tengely, mindkettőn 6 lámpa. Egyetem sugárút: csak 5 lámpa, ezért kiesett. A 30 perces próbán egyik hálózaton sem volt teleportálás.
- **Döntések (és miért):** A Böszörményi úti területet javasoljuk megtartani, mert ott van egyenes, 1,5 km-es, sok lámpás tengely, ami a GLOSA-hoz és a tér–idő diagramhoz kell. A folyosó kiválasztása (Füredi út vagy Böszörményi út) Barni döntésére vár.
- **Problémák és megoldások:** Az Overpass-letöltés lassú volt (területenként kb. 6 perc), két területnél újra kellett próbálni, ezért a nyers OSM-fájlt (gzip-pel tömörítve) a repóba tesszük. Az utcanevekhez kell a `--output.street-names` opció. A sumolib geokoordináta-átváltásához `pyproj` kellene, ezt egyelőre nem használjuk.
- **Commitok:** `M1: próbaimport eredménye és terv`
- **Ráfordított idő:** 1,5 óra
- **Állapot:** folyamatban
