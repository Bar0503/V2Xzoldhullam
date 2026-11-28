# M5 – Kísérletfuttató

Dátum: 2026-11-28 · Eredmények: [EREDMENYEK.md](EREDMENYEK.md)

## Futtatás

```bash
# WSL terminál, aktivált venv, a repó gyökeréből
python experiments/run_batch.py                 # a teljes mátrix (160 futás, kb. 160 s 8 szálon); a kész futásokat kihagyja
python experiments/run_batch.py --only S3 --force
python analysis/aggregate.py                    # → results/summary.csv + Markdown-táblázat
```

## A kísérleti mátrix (`config/experiments.yaml`)

| Forgatókönyv | Mi változik | Változatok |
| --- | --- | --- |
| S0 | alapeset, nincs V2X | 1 |
| S1 | penetráció 25 / 50 / 75 / 100%, saját GLOSA, v_min 5 | 4 |
| S1_vmin3 | ugyanez v_min 3 m/s-mal | 4 |
| S2 | hatótáv 100 / 200 / 300 m, 50%-on | 3 |
| S3 | csomagvesztés 0 / 20% × késleltetés 0 / 2 lépés, 100%-on | 4 |
| S4, S4_vmin3 | beépített `device.glosa`, ugyanazok a penetrációk | 8 |
| S6, S6_vmin3 | (M7) sorhossz-tudatos saját GLOSA, ugyanazok a penetrációk | 8 |

Mindegyik 5 seed-del (1–5) fut, összesen 160 futás (az M5-ben még 120, az S6 az M7-ben került be). Egy listás paraméter a változatok Descartes-szorzatát adja. A mappanév a paraméterekből áll össze, pl. `output/S3/p1.00_loss0.20_d2/s3/`. FCD csak a tér–idő ábrához kijelölt 4 futásban készül (`fcd_runs`), így az egész kimenet kb. 230 MB.

## Felépítés és döntések

- **libsumo** (`v2x_glosa/sim.py`): a `V2X_LIBSUMO=1` környezeti változó a TraCI helyett a libsumo-t tölti be, ugyanazzal az API-val. A SUMO a Python-folyamatban fut, socket nélkül. Ellenőrizve: a TraCI-s és a libsumo-s futás bitre azonos mérőszámokat ad. A GUI-hoz továbbra is TraCI kell (a runner ezt ellenőrzi).
- **Párhuzamosítás** (`experiments/run_batch.py`): `ProcessPoolExecutor`, `max_tasks_per_child=1`, tehát minden futás friss folyamatban, mert a libsumo folyamatonként egy szimulációt kezel. A kész futásokat (ahol van `metrics.json`) kihagyja, így megszakítás után folytatható.
- **Zavart kommunikáció** (`MessageChannel` a `v2x.py`-ban): üzenetenként `packet_loss` valószínűséggel elvész. Saját, seed-elt `random.Random` példányt használ, eltolt seed-del, így független a felszereltség sorsolásától. Elveszett üzenet esetén a jármű a legutóbbi ajánlást tartja. A késleltetésnél a naiv vevő a zöld ablakokat `delay_steps × lépésköz` másodperccel későbbre várja (`shift_windows`).
- **Beépített referencia** (S4): `--device.glosa.probability <penetráció>`, `--device.glosa.range`, `--device.glosa.min-speed` és `--device.glosa.max-speedfactor`, a saját algoritmussal azonos értékekkel. A dokumentáció szerint a lámpákon nem kell semmit beállítani, és az eszköz minden lámpára működik. Közben a saját felszerelés és GLOSA ki van kapcsolva.
- **Kényelmi mérőszám:** a gyorsulás szórását mostantól a TraCI-ból (`getAcceleration`) számoljuk a folyosó járműveire, nem az FCD-ből. Így az FCD kikapcsolható, a mérőszám mégis minden futásban megvan.

## Menet közben talált hiba: rossz RSU szolgált ki

Az M2-ben a kiszolgáló RSU a **legközelebbi** volt. A Füredi úton a lámpák 250 m-re vannak egymástól, a körök 200 m-esek, tehát átfedik egymást. Egy lámpán áthaladt jármű így még sokáig a mögötte maradt RSU-hoz tartozott, és mivel annak a lámpája már nem a következő lámpája, **nem kapott ajánlást**.

Javítás (`assign_serving`): ha a jármű a következő lámpájához tartozó RSU körében van, az szolgálja ki, különben a legközelebbi. A hatás 100% penetráció mellett: v_min 5-tel 2,23 helyett 1,95, v_min 3-mal 1,60 helyett 1,13 megállás járművenként (seed 42). Az M3–M4 dokumentumok számai a javítás előttiek, a végleges számok az [EREDMENYEK.md](EREDMENYEK.md)-ben vannak.

## Tesztek

29 pytest-teszt, köztük:
- `test_batch.py`: a csomagvesztés aránya és determinizmusa, a késleltetett ablakok, a mátrix kibontása, a mappanevek és az FCD-kijelölés;
- `test_v2x.py::test_assign_serving_prefers_rsu_of_next_light`: a fenti hiba regressziós tesztje.
