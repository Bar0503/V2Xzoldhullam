# M1 – Debreceni hálózat

Dátum: 2026-11-28

> **Későbbi módosítás (M7):** a folyosó-flow-k eredetileg a Füredi út szélső élein indultak és értek véget, így a 6 lámpából csak 4-en haladtak át. Az M7 óta a Balmazújvárosi úttól a Hadházi útig mennek (2,14 km, mind a 6 lámpa), lásd [M7_sorhossz.md](M7_sorhossz.md). Az alábbi alapeset-számok a régi, 4 lámpás változatra vonatkoznak. A végleges számok: [EREDMENYEK.md](EREDMENYEK.md).

## Terület és folyosó

- **Próbaimport** (részletek a [naplóban](NAPLO.md), ábra: [media/m1_probaimport.png](media/m1_probaimport.png)):

  | Jelölt | Lámpák | Megjegyzés |
  | --- | --- | --- |
  | Belváros (Petőfi tér – Kálvin tér) | 34 | nincs összefüggő folyosó, a Piac utca kb. 500 m, 3 lámpa |
  | **Böszörményi út környéke** | **27** | két egyenes, kb. 1,5 km-es tengely, mindkettőn 6 lámpa |
  | Egyetem sugárút | 5 | kevés lámpa |

- **Döntés:** a Böszörményi úti terület (bbox `21.5990,47.5300,21.6300,47.5500`), a folyosó pedig a **Füredi út**: 6 lámpa, 250–650 m-es közökkel. Ez jól illik a 200 m-es RSU-hatótávhoz, mert a körök alig fedik egymást, és a tér–idő diagramon tisztán elkülönülnek a csomópontok. A Böszörményi úton egy 880 m-es rés van, és két lámpa csak 100–140 m-re áll egymástól, ezért esett ki.

## Építés

```bash
# WSL terminál, aktivált venv, a repó gyökeréből
bash scenario/build_network.sh
```

A szkript lépései:

1. **OSM:** a `scenario/osm/boszormenyi_bbox.osm.xml.gz` a repóban van. Csak akkor tölt le újat (`osmGet.py`), ha ez hiányzik. A letöltés lassú (kb. 6 perc), és az OSM idővel változik, ezért a rögzített nyers adat a reprodukálhatóság alapja.
2. **netconvert** a `scenario/netconvert.netccfg` alapján. Ezt a konfigot a netconvert maga generálta (`--save-configuration`), így minden opció biztosan létezik.

   | Opció | Miért |
   | --- | --- |
   | `junctions.join`, `tls.join` | az OSM egy kereszteződést sok kis csomópontként ír le, ezeket összevonja |
   | `tls.guess-signals`, `tls.discard-simple` | az OSM-ben a lámpák gyakran a stopvonal előtti pontokon vannak; ezeket a csomóponthoz rendeli, a „nem igazi” kereszteződések lámpáit eldobja |
   | `tls.default-type static` | **fix idejű lámpák**: a GLOSA kiszámítható váltási időre épít |
   | `keep-edges.by-vclass passenger`, `remove-edges.isolated` | csak autóval járható élek, a leszakadt darabok nélkül |
   | `geometry.remove`, `roundabouts.guess`, `ramps.guess` | egyszerűbb geometria, körforgalmak és fel-/lehajtók felismerése |
   | `output.street-names`, `output.original-names` | utcanevek és OSM-azonosítók a hálózatban (a folyosót név alapján keressük) |

3. **polyconvert:** épületek és zöldterületek a GUI-hoz (`debrecen.poly.xml`), a hálózat határára vágva.
4. **Háttérforgalom:** `randomTrips.py`, seed 42, 2 s-onként egy jármű 30 percig. A `fringe-factor 10` miatt a járművek többnyire a hálózat széléről indulnak, és ott is érnek véget.
5. **Folyosó-flow:** a `scenario/make_corridor_flows.py` utcanév alapján megkeresi a Füredi út két végét, és irányonként 400 jármű/óra flow-t ír. Az útvonalat a SUMO számolja (`from`/`to`). Az élazonosítókat nem írjuk be kézzel, így egy új OSM-letöltés után sem kell javítani őket.

Járműtípusok (`scenario/vtypes.add.xml`): a `mixed` eloszlásban van egy `car` (szürke) és egy `car_v2x` (türkiz) típus. A V2X-penetráció ennek a valószínűsége, M1-ben 0%.

## Feltételezések (README-be is)

- A lámpaprogramokat a netconvert generálja, **nem a valós debreceni időzítések**: mind a 27 lámpa fix idejű, 90 s-os ciklussal.
- A forgalom szintetikus (véletlen háttér + folyosó-flow), nem mért debreceni forgalom.

## Ellenőrzés: 30 perces futás

`sumo -c scenario/debrecen.sumocfg` (30 perc forgalomgenerálás, a futás 2400 s-ig tart):

| Mérőszám | Érték |
| --- | --- |
| Beillesztett jármű | 1300 (900 háttér + 400 folyosó) |
| Teleportálás | **0** |
| Ütközés | 0 (1 vészfékezés) |
| Futás végén még úton | 1 jármű (1694 s-kor indult, még halad) |
| Futásidő fej nélkül | kb. 1,8 s |

**Alapeset a Füredi úti folyosón** (0% V2X, ezt kell majd a GLOSA-nak javítania):

| Mérőszám | Átlag / jármű |
| --- | --- |
| Útvonalhossz | 1778 m |
| Menetidő | 218 s |
| Várakozási idő | 63 s |
| Megállások száma | **2,44** |

A sumo-gui ezzel a konfiggal elindul WSLg-n (`--delay 0` mellett 600 szimulációs másodperc kb. 1,5 s alatt).

## Barni teendői (ellenőrzés szemmel)

```bash
cd ~/projects/V2Xzoldhullam && source .venv/bin/activate
sumo-gui -c scenario/debrecen.sumocfg      # Play: sötét háttér, szürke autók, épületek
netedit scenario/debrecen.net.xml          # a Füredi út 6 csomópontja: furcsa összevonás, hiányzó kanyarodás?
```

Ha netedit-ben javítani kell valamit, azt ne a `debrecen.net.xml`-ben mentsd, hanem a netconvert-konfigba vagy egy patch-fájlba kerüljön, különben a következő build felülírja.
