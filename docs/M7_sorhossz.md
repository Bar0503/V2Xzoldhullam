# M7 – Sorhossz-tudatos GLOSA (és a folyosó kiterjesztése)

Dátum: 2026-11-28 · Eredmények: [EREDMENYEK.md](EREDMENYEK.md)

![Sorhossz-tudatos GLOSA](media/fig_sorhossz.png)

## 1. A folyosó kiterjesztése mind a 6 lámpára

Az M6-ban derült ki, hogy a folyosó-flow-k a Füredi út 6 lámpás csomópontja közül csak 4-en haladtak át. A Füredi út a két szélső csomópontnál ér véget: nyugaton Balmazújvárosi útként, keleten Hadházi útként folytatódik.

**Javítás** (`scenario/make_corridor_flows.py`): ha a folyosó első éle egy lámpás csomópontból indul, a flow a csomópontba a folyosó irányából befutó éllel indul (`extend_before`). Ha az utolsó éle lámpás csomópontba fut, a csomópontból továbbvezető éllel ér véget (`extend_after`). Az új útvonal kelet felé `-1014615524#1` (Balmazújvárosi út) → `1095292053` (Hadházi út), 2,14 km, irányonként 6 lámpa. Az FCD-szűrő élei (`corridor_edges.txt`) a hosszabbítással bővültek. A 30 perces teszt: 0 teleportálás, 0 ütközés, 0 vészfékezés.

Minden szám megváltozott, a teljes mátrix újrafutott (160 futás, 159 s). Az alapeset most 2,67 megállás járművenként (korábban 4 lámpán 2,47).

## 2. Sorhossz-tudatos döntés

**Probléma:** a sebességprofilokon látszott, hogy a zöld elejére időzített jármű a lámpa előtt még be-beesik. Zöldre váltáskor ugyanis ott áll még a sor, ami csak fokozatosan oszlik fel.

**Modell** (`glosa.apply_queue`, tiszta függvény): ha a jármű sávján `n` jármű áll a stopvonal előtt, a sor `n × h` másodperc alatt hagyja el a stopvonalat (h = telítési követési idő, alapból 2 s). A mi járművünk számára így minden zöld ablak eleje ennyivel később van:

```python
discharge = queued_vehicles * headway_s
shifted = [GreenWindow(w.start + discharge, w.end) for w in windows]
return [w for w in shifted if w.start < w.end]   # amit a sor teljesen kitölt, kiesik
```

- A mostani zöld (start = 0) is eltolódik: ha még áll a sor, nem gyorsítunk bele.
- Az ablak vége nem változik, a zöld attól még akkor ér véget.
- **Sorhossz** (`SignalTiming.queue_length`): `traci.lane.getLastStepHaltingNumber(sáv)` azon a bejövő sávon, amely a jármű link-indexéhez tartozik (`getControlledLinks`). Egy hívás járművenként.
- Bekapcsolás: `glosa.use_queue: true` a konfigban, vagy `--queue` a runnernél. A kísérletben ez az S6 / S6_vmin3.

**Példa** (`tests/test_glosa.py`): piros, a zöld 20 s múlva jön, a jármű 160 m-re van. Sor nélkül 160/20 = 8 m/s. 5 álló járművel 10 s-mal később „kezdődik” a zöld, tehát 160/30 = 5,3 m/s.

## 3. Eredmény

| Penetráció (v_min 3) | Megállás: saját | Sorhossz-tudatos | V2X-es autók: saját → sorhossz-tudatos |
| --- | --- | --- | --- |
| 25% | 2,50 | 2,36 (−6%) | 2,31 → 2,01 (−13%) |
| 50% | 2,10 | 1,97 (−6%) | 1,93 → 1,76 (−9%) |
| 75% | 1,58 | 1,49 (−6%) | 1,50 → 1,41 (−6%) |
| 100% | 1,17 | 1,18 | 1,17 → 1,18 |

**Értelmezés:** a sor ott számít, ahol van. Alacsony penetrációnál a felszerelés nélküli autók valódi sort építenek a piros előtt, és a V2X-es autó, amely ezt figyelembe veszi, 13%-kal ritkábban áll meg. 100%-nál minden autó begördül, alig van álló sor, így a bővítésnek nincs mit javítania. A várakozás és a menetidő egyik penetráción sem romlik.

**Ami ebből a beépített GLOSA-val való összevetésre következik:** a megállásbeli különbség (100%, v_min 3: 1,17 vs. 1,07) nem a sor kezeléséből adódik. A következő jelölt a sebességprofil: a beépített eszköz a lámpa előtt visszagyorsít (trapéz), a saját algoritmus az állandó célsebességet a stopvonalig tartja.

## 4. Korlátok és továbblépés

- Csak az álló (< 0,1 m/s) járműveket számoljuk. A lassan araszoló sor vége kimarad. Jobb közelítés lehetne a sávon lévő összes jármű a jármű előtt (`getLastStepVehicleIDs` + pozíció).
- A telítési követési idő állandó (2 s), és nem számol az indulási veszteséggel.
- A sor a jármű odaérkezéséig még nőhet, ezt a modell nem jósolja.
