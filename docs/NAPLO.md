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
- **Commitok:** `85bb962` – `M1: próbaimport eredménye és terv`
- **Ráfordított idő:** 1,5 óra
- **Állapot:** folyamatban

## 2026-11-28 · M1 – Debreceni hálózat (build, forgalom, teszt)
- **Mit csináltunk:** Elkészült a reprodukálható build: `scenario/build_network.sh`, amely az OSM-ből netconvert, polyconvert, randomTrips és folyosó-flow lépéseken át építi fel a forgalmat. Mellé került a `netconvert.netccfg`, a `make_corridor_flows.py`, a `vtypes.add.xml` (car / car_v2x eloszlás, 0% V2X), a `debrecen.sumocfg` és a `gui-settings.xml`. A nyers OSM tömörítve a repóba került. A 30 perces fej nélküli teszten nem volt teleportálás és ütközés. A sumo-gui elindul WSLg-n. Összefoglaló: `docs/M1_halozat.md`.
- **Döntések (és miért):** A folyosó a Füredi út (Barni jóváhagyásával), mert 6 lámpa van rajta 250–650 m-es közökkel. A netconvert-opciók konfigfájlban vannak, amit a netconvert maga generált, így nincs kitalált opció. A folyosó végeit utcanév alapján keressük meg, nem kézzel beírt élazonosítóval. A V2X-penetráció egy vTypeDistribution valószínűsége, így később egy számmal állítható. A lámpák fix idejűek, 90 s-os ciklussal.
- **Problémák és megoldások:** A `randomTrips.py` nem engedi együtt a `--vehicle-class` opciót és a `type` trip-attribútumot, ezért a vehicle-class kimaradt (a hálózatban úgyis csak személyautós élek vannak). A netedit-es szemrevételezés Barnira vár. A teszt alapján nincs olyan hiba, ami beragadást vagy teleportálást okozna.
- **Eredmények (alapeset, Füredi út):** 1778 m, 218 s menetidő, 63 s várakozás, 2,44 megállás járművenként.
- **Commitok:** `d8ba917` – `M1: debreceni hálózat, forgalom és build-szkript (Füredi út folyosó)`, `6fb3021` – `M1: a randomTrips melléktermékének törlése a build-szkriptben`
- **Ráfordított idő:** 3 óra
- **Állapot:** kész

## 2026-11-28 · M2 – RSU-k és hatótáv
- **Mit csináltunk:** Elkészült a `v2x_glosa` csomag első öt modulja: `config.py` (a YAML-t dataclass-okba tölti), `rsu.py` (RSU-elhelyezés), `v2x.py` (felszerelés és hatótáv-felismerés), `viz.py` (körök, vonalak, színek) és `runner.py` (fő ciklus, `--gui` kapcsolóval). Mellé került a `config/default.yaml`, 9 pytest-teszt és a `pyproject.toml`. A GUI-ban a 6 RSU-kör megjelenik, a belépő V2X-es autók zöldre váltanak, és vonal köti őket az RSU-hoz. Ezt `gui.screenshot`-tal ellenőriztük, a képek a `docs/media/` mappában vannak. Összefoglaló: `docs/M2_rsu.md`.
- **Döntések (és miért):** Csak a Füredi út 6 lámpájánál van RSU (Barni jóváhagyásával), a `scope: all` opció megmaradt. A felismerés context subscription egy láthatatlan POI-ra, mert RSU-nként egyetlen választ ad, és az összevont lámpáknál is működik. A felszereltséget a runner osztja ki induláskor, saját seed-elt `random.Random` példánnyal, így a penetráció egy konfigérték. Átfedésnél a legközelebbi RSU szolgál ki. A tiszta függvények TraCI nélkül tesztelhetők (`classify`, `assign_to_nearest`, `centroid`, `circle_shape`, injektálható `set_type`).
- **Problémák és megoldások:** A 10-es rétegű, kitöltött körök eltakarták a járműveket, és túl sötétek voltak. Ezért a körök a 0-s rétegre kerültek (az utak alá), halványabb színnel, a vonalak pedig külön, 10-es rétegre (az utak fölé). Az első képernyőképeken a 0-s/1-es rétegű vonalak az utak alatt eltűntek, ezt is ez oldotta meg.
- **Eredmények:** 50% penetráció, 200 m: 634 V2X-es jármű, egyszerre legfeljebb 48 kiszolgált, átlagosan 26,5 / lépés.
- **Commitok:** `27032d7` – `M2: RSU-k, hatótáv-felismerés és V2X-megjelenítés`
- **Ráfordított idő:** 3,5 óra
- **Állapot:** kész

## 2026-11-28 · M3 – GLOSA
- **Mit csináltunk:** Elkészült a saját GLOSA. A `glosa.py` tiszta Python döntés: zöld ablakok és sebességsáv alapján ad állapotot (áthalad, gyorsít, lassít, megáll) és célsebességet. A `signal_timing.py` a lámpaprogramból számolja ki egy jelzőfej zöld ablakait. Az `advisor.py` a `getNextTLS` alapján csak annak a járműnek ad ajánlást, amelynek a következő lámpája a kiszolgáló RSU-é, és ezt `setSpeed`-del alkalmazza (`setSpeed(-1)`-gyel adja vissza a vezérlést). A GUI-ban a színek az állapotot mutatják, a jármű paraméterei között ott az ajánlás, és van `--track` kamerakövetés. 19 pytest-teszt zöld. A hello world is kiírja már a lámpaállapotot és a váltásig hátralévő időt. Összefoglaló, soronkénti magyarázattal: `docs/M3_glosa.md`.
- **Döntések (és miért):** A lépésköz 1 s maradt (Barni jóváhagyásával). A döntés a jármű saját tempójához (sávhatár × sebességszorzó) mér, nem a pillanatnyi sebességhez, különben a lassított jármű oszcillálna. Az első elérhető ablakot választja, azon belül a leggyorsabb sebességet. A sárgát nem zöldnek veszi. `v_min = 5 m/s`, `v_max = sávhatár × 1,1`, mint a beépített `device.glosa`-nál. A döntési magot is én írtam meg Barni kérésére, a magyarázat a dokumentációban van.
- **Problémák és megoldások:** A próbafuttatásban a gyors (sebességszorzó > 1,1) sofőrök „lassít” állapotba kerültek v_max-ra, pedig zöldben értek volna oda. Megoldás: a saját tempót felülről v_max-szal vágjuk, teszt is van rá. A követett jármű első képernyőképein a kamera túl távol volt, ezért nagyobb nagyítással (2500%) újra kellett készíteni őket.
- **Eredmények (egy seed, Füredi út):** 0%: 2,44 megállás / jármű, 63,4 s várakozás. 100%, 200 m, v_min 5: 2,23 / 58,5 s. 100%, 200 m, v_min 3: 1,60 / 38,5 s (−34% / −39%). 100%, 300 m, v_min 3: 1,40 / 33,1 s. A menetidő nem változott. A szűk keresztmetszet a v_min: 200 m-ről egy 40 s-os piros 5 m/s-mal épp nem várható ki.
- **Commitok:** `c0fc1c8` – `M3: saját GLOSA-algoritmus, zöldablak-számítás és sebességajánlás`
- **Ráfordított idő:** 4 óra
- **Állapot:** kész

## 2026-11-28 · M4 – Mérés
- **Mit csináltunk:** A runner `--record <forgatókönyv>` kapcsolója bekapcsolja a SUMO tripinfo- és emissziós kimenetét, valamint a folyosó éleire szűrt, gyorsulást is tartalmazó FCD-t. Mindez az `output/<forgatókönyv>/p<penetráció>/s<seed>/` mappába kerül, mellé a ténylegesen használt konfiguráció (`params.yaml`) és a `metrics.json`. Új parancssori kapcsoló a `--seed` és a `--v-min`. Új modul a `v2x_glosa/metrics.py` (a tripinfo összesítése, a gyorsulás szórása FCD-ből, saját zöldre érkezés mérőszám `PassageTracker`-rel) és az `analysis/compare.py` (Markdown-összevető táblázat). A build-szkript elkészíti a `scenario/corridor_edges.txt`-t is az FCD-szűréshez. 25 teszt zöld. Összefoglaló: `docs/M4_meres.md`.
- **Döntések (és miért):** Csak a folyosó flow-it mérjük (`corridor_*`), így a hálózat szélén zajló forgalom nem torzít. A „zöldre érkezés” viselkedési definíció: a lámpa előtti 150 m-en nem állt meg. A SUMO 1.28 a CO₂-t és az üzemanyagot mg-ban adja (egy 1,78 km-es útra 110 g üzemanyag ≈ 8 l/100 km, ez ellenőrizte a mértékegységet), a literre váltás benzinsűrűséggel (742 g/l) történik. Az FCD-t a folyosó éleire szűrjük (`--fcd-output.filter-edges.input-file`), így futásonként kb. 19 MB.
- **Problémák és megoldások:** Teljes FCD-vel egy futás kb. 50 MB lett volna, a szűréssel kb. 19 MB. 100% GLOSA mellett 3 vészfékezés történt (0%-nál 1) ugyanannál az összevont csomópontnál, háttérjárművel, ütközés nélkül. Ezt megfigyelésként rögzítettük.
- **Eredmények (seed 42, 200 m):** 0%: 2,44 megállás, 63,4 s várakozás, 253 g/km CO₂, 40% zöldre érkezés. 100%, v_min 5: 2,23 (−9%), 58,5 s, 251 g/km, 46%. 100%, v_min 3: 1,60 (−34%), 38,5 s (−39%), 247 g/km (−2%), 61%. A menetidő egyik esetben sem nőtt. A CO₂-csökkenés kisebb a vártnál.
- **Commitok:** `85f7ff4` – `M4: mérés (tripinfo, emisszió, FCD), folyosó-mérőszámok, zöldre érkezés, összevetés`
- **Ráfordított idő:** 3 óra
- **Állapot:** kész

## 2026-11-28 · M5 – Kísérletfuttató
- **Mit csináltunk:** Elkészült a kötegelt kísérletfuttatás. A `config/experiments.yaml` a mátrix: S0, S1 (penetráció), S1_vmin3, S2 (hatótáv), S3 (csomagvesztés és késleltetés), S4/S4_vmin3 (a beépített `device.glosa`), mindegyik 5 seed-del, összesen 120 futás. Az `experiments/run_batch.py` párhuzamosan futtat, libsumo-val, a kész futásokat kihagyja. Az `analysis/aggregate.py` átlagot és szórást számol (`results/summary.csv`). Új a `v2x_glosa/sim.py` (TraCI/libsumo-kapcsoló) és a `MessageChannel` (csomagvesztés, késleltetés). A teljes mátrix 100 s alatt fut le 8 szálon. 29 teszt zöld. Dokumentáció: `docs/M5_kiserletek.md`, `docs/EREDMENYEK.md`.
- **Döntések (és miért):** libsumo a mérésekhez: ellenőrizve, hogy a TraCI-s futással bitre azonos eredményt ad. Minden futás friss folyamatban (`max_tasks_per_child=1`). A késleltetést naiv vevővel modelleztük: a zöldet későbbre várja. Csomagvesztésnél a jármű a legutóbbi ajánlást tartja. A beépített GLOSA a saját algoritmussal azonos paraméterekkel fut. A gyorsulás szórása mostantól TraCI-ból jön, így az FCD csak 3 kijelölt futásban készül (kb. 170 MB az egész kimenet).
- **Problémák és megoldások:** A beépített GLOSA azonos beállítással jóval kevesebb megállást adott, ez vezetett egy hiba megtalálásához. Átfedő köröknél a legközelebbi RSU szolgált ki, ami gyakran a már elhagyott lámpáé volt, így a jármű nem kapott ajánlást. A javítás (`assign_serving`): a következő lámpa RSU-ja szolgál ki. Ez 100%, v_min 3 mellett 1,60-ról 1,13-ra csökkentette a megállásokat (seed 42). Regressziós teszt is van rá.
- **Eredmények (5 seed):** S0: 2,47 megállás, 62,9 s várakozás, 252 g/km CO₂, 40% zöldre érkezés. Saját GLOSA 100%, v_min 5: 1,99 (−19%), 53,5 s, 248 g/km, 52%. Saját GLOSA 100%, v_min 3: 1,06 (−57%), 19,1 s (−70%), 243 g/km (−4%), 75%. Beépített 100%, v_min 3: 0,70 (−72%), 24,0 s, 240 g/km (−5%), 84%. Hatótáv: 100 m-en nincs hatás. 20% csomagvesztés: nincs érdemi hatás. 2 s késleltetés: a CO₂ +3,6%, a menetidő +1%.
- **Commitok:** `5d9202c` – `M5: kísérletfuttató (libsumo, párhuzamos mátrix), zavart kommunikáció, beépített GLOSA referencia, RSU-kiválasztás javítása`
- **Ráfordított idő:** 4,5 óra
- **Állapot:** kész

## 2026-11-28 · M6 – Eredményábrák
- **Mit csináltunk:** Az `analysis/plots.py` egy paranccsal (kb. 3 s) generálja az öt ábrát a `docs/media/` mappába: a tér–idő diagramot (0% vs. 100% GLOSA, piros és sárga fázisokkal), a penetrációs görbéket (megállás, várakozás, CO₂; saját vs. beépített, v_min 5 és 3, ± szórás), egy jármű sebességprofilját, a hatótáv és a zavart kommunikáció ábráját, valamint a felszerelt és felszerelés nélküli járművek bontását. A README-be és az EREDMENYEK.md-be is bekerültek. Összefoglaló: `docs/M6_abrak.md`.
- **Döntések (és miért):** Egységes, a palettavalidátorral ellenőrzött kategorikus színek: kék a saját, narancs a beépített, türkizzöld a felszerelés nélküli. A v_min-t vonalstílus és jelölő kódolja, nem csak a szín. A CO₂-ot pontdiagram mutatja, nem levágott oszlop. A lámpaállapotot a hálózat fix programjaiból számoljuk (minden offset 0), nem kell hozzá újabb szimuláció. A sebességprofilhoz a szkript maga választja ki azt a járművet, amelynél a GLOSA a legtöbb megállást spórolta meg.
- **Problémák és megoldások:** Az ábrák készítése közben derült ki, hogy a folyosó-flow-k a Füredi út 6 lámpás csomópontja közül csak 4-en haladnak át: a két végcsomópont mellett indulnak, illetve érnek véget. A dokumentációt pontosítottuk (README, EREDMENYEK, M6). A folyosó kiterjesztése mind a 6 lámpára Barni döntésére vár. Az első penetrációs ábrán a cím és a jelmagyarázat összeért, a kommunikációs ábrán levágott oszlop volt. Mindkettőt javítottuk.
- **Eredmények:** A felszerelés nélküli autók is profitálnak: v_min 3 mellett 75%-os penetrációnál a megállásuk 2,47-ről 1,79-re csökken (−28%), v_min 5 mellett 2,11-re. A tér–idő ábrán jól látszik a lépcsős pályák helyetti begördülés.
- **Commitok:** `a5ada2c` – `M6: eredményábrák (tér–idő, penetráció, sebességprofil, hatótáv/kommunikáció, felszerelt bontás)`
- **Ráfordított idő:** 3 óra
- **Állapot:** kész

## 2026-11-28 · M7 – Folyosó-kiterjesztés és sorhossz-tudatos GLOSA
- **Mit csináltunk:** (1) A folyosó-flow-k mostantól mind a 6 lámpán áthaladnak (Barni döntése alapján). A `make_corridor_flows.py` `extend_before` és `extend_after` függvénye a szélső lámpás csomópontokon túl, a Balmazújvárosi úttól a Hadházi útig viszi a flow-t (2,14 km). Az FCD-szűrő is bővült. (2) Elkészült a sorhossz-tudatos GLOSA: a `glosa.apply_queue` a sor feloldódási idejét (álló járművek × 2 s) a zöld ablakok elejéhez adja, a `SignalTiming.queue_length` a link bejövő sávján méri a sort. Bekapcsolás: `glosa.use_queue`, illetve `--queue`. (3) Új kísérleti változatok (S6, S6_vmin3), a teljes mátrix újrafutott (160 futás, 159 s), az ábrák újragenerálódtak, új a `fig_sorhossz.png`. 31 teszt zöld. Dokumentáció: `docs/M7_sorhossz.md`, `docs/EREDMENYEK.md` (új számok).
- **Döntések (és miért):** A folyosó-kiterjesztés általános szabály (lámpás végcsomópont esetén egy él hosszabbítás a folyosó irányában), nem kézzel beírt él-ID. A sor modellje egyszerű és tesztelhető: az ablak eleje eltolódik, a vége nem; amit a sor teljesen kitölt, az az ablak kiesik. A sort az álló járművek számával mérjük, a jármű link-indexéhez tartozó bejövő sávon.
- **Problémák és megoldások:** Az időveszteség (timeLoss) a beépített GLOSA-nál félrevezetően alacsony (74 s vs. 97 s), mert az eszköz a sebességszorzót emeli, és ezzel a SUMO viszonyítási alapját is. A két rendszert ezért a menetidővel hasonlítjuk össze (azonos). Ezt dokumentáltuk.
- **Eredmények (5 seed, 6 lámpa):** S0: 2,67 megállás, 66,4 s várakozás. Saját 100%, v_min 3: 1,17 (−56%), 24,6 s (−63%). Beépített 100%, v_min 3: 1,07 (−60%), 33,0 s (−50%). Sorhossz-tudatos: 25–75%-on −6% megállás (a V2X-es autóknál 25%-on −13%), 100%-on nincs hatás. A sima autók 75%-nál −32%. 2 s késés: a CO₂ +7,4%.
- **Commitok:** `9b743ba` – `M7: folyosó kiterjesztése mind a 6 lámpára, sorhossz-tudatos GLOSA, újrafuttatott mátrix`
- **Ráfordított idő:** 4 óra
- **Állapot:** kész

## 2026-11-28 · M8 – Csomagolás
- **Mit csináltunk:** Elkészült a demó-GIF a README tetejére (`experiments/record_demo.py`: sumo-gui képkockák `gui.screenshot`-tal, Pillow-os összefűzés, 3,8 MB). Bekerült a MIT licenc (`LICENSE`, az OSM-adat ODbL-megjelölésével), és elkészült a végleges README (mit látsz, eredmények, gyorsindítás, parancsok, felépítés, korlátok, licenc). Lefutott a „15 perces” próba egy friss klónnal: telepítés, tesztek, futtatás és egy S0-mátrix kb. 1 perc 40 s alatt, és a számok pontosan egyeztek a repóbeliekkel. Összefoglaló: `docs/M8_csomagolas.md`.
- **Döntések (és miért):** MIT a kódra (Barni döntése), az OSM-adat ODbL alatt marad. A GIF Pillow-val készül, mert az ffmpeg nincs a gépen, és így nem kell új rendszerfüggőség. A git-történetet nem írtuk át, mert a mérföldkövenkénti commitok már rendezettek és publikusak. A runner egy általános `on_step` visszahívást kapott, a demófelvétel ezt használja.
- **Problémák és megoldások:** Az első GIF-en (1100%-os nagyítás) a járművek alig látszottak, ezért 2200%-os nagyítással és 640 px szélességgel készült újra (6,8 MB helyett 3,8 MB).
- **Commitok:** `bd720a4` – `M8: demó-GIF, MIT licenc, végleges README`, `5476de6` – `M8: csomagolás dokumentálása, napló`
- **Ráfordított idő:** 2,5 óra
- **Állapot:** kész

## 2026-11-28 · Végső ellenőrzés
- **Mit csináltunk:** Átfogó ellenőrzés a projekt egészén. (1) Automatikusan: 38 teszt zöld (új: `tests/test_config.py`), `pip check` rendben, ruff statikus elemzés és formázás (a beállítás bekerült a `pyproject.toml`-ba, a `ruff` a requirements-be). (2) Reprodukálhatóság: a hálózat újraépítése az OSM-ből bitre azonos fájlokat adott (csak a „generated on” időbélyeg változik); az `aggregate.py` bájtra azonos `summary.csv`-t ad; egy futás megismétlése bitre azonos `metrics.json`-t ad; a friss klónos próba (M8) is egyezett. (3) GUI-füstpróba: saját, sorhossz-tudatos és beépített GLOSA. (4) Dokumentáció: a README és az EREDMENYEK számai egyeznek a `summary.csv`-vel; nincs törött belső hivatkozás; az M1–M5 dokumentumokban jelöltük, mi változott később. (5) A git-történet rendezett: minden commit szerzője Bar0503, társszerző-sor sehol nincs.
- **Döntések (és miért):** A parancssori felülírások (`--penetration` stb.) után is lefut a konfig-ellenőrzés (`validate_config`), és érthető hibaüzenetet ad. A `zip()` hívások `strict=True`-t kaptak, így egy hosszeltérés azonnal kiderül. A verzió 1.0.0 lett.
- **Problémák és megoldások:** (1) A sorhossz-ábra harmadik panelje az időveszteséget mutatta, ami a beépített GLOSA-nál nem összevethető (a sebességszorzó emelése a viszonyítási alapot is eltolja), ezért CO₂-ra cseréltük. (2) A felszerelt bontás kézzel parszolta a `params.yaml`-t, ezt rendes YAML-olvasásra cseréltük. (3) Egy png-fájlon tévesen futtatható jogosultság volt, ezt levettük, a két shell-szkript futtatható lett.
- **Commitok:** `b8abb83` – `Végső ellenőrzés: ruff, konfig-ellenőrzés, ábra- és dokumentációjavítások`
- **Ráfordított idő:** 2 óra
- **Állapot:** kész
