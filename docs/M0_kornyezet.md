# M0 – Környezet

Dátum: 2026-11-28

## Kiinduló állapot (a gépről kiolvasva)

| Elem | Érték |
| --- | --- |
| OS | Windows 11 + WSL2, **Ubuntu 26.04 LTS** (resolute), kernel 6.18.33.2-microsoft-standard-WSL2 |
| SUMO | telepítve volt: **1.25.0** az Ubuntu `universe` tárolóból (`/usr/bin/sumo`, `SUMO_HOME=/usr/share/sumo` az `/etc/profile.d/sumo.sh`-ból) |
| WSLg | **működik**: `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, a `/mnt/wslg` létezik |
| Python | **3.14.4** (`/usr/bin/python3`), `python3-venv` és `python3-pip` telepítve |
| Egyéb | a `~/.local`-ban egy régebbi `traci`/`sumolib` 1.27.1 (felhasználói pip-telepítés) |

## 1. Döntés: pip (`eclipse-sumo`) a venv-be

**Választás: pip.** Indoklás:

- **Verzió.** Az Ubuntu 26.04 saját csomagja 1.25.0, a cél 1.28.x. A PyPI-n az `eclipse-sumo` 1.28.0 elérhető. (A `ppa:sumo/stable` is támogatja a resolute-ot, tehát az apt út is járható lett volna.)
- **Reprodukálhatóság.** A verzió a `requirements.txt`-ben rögzítve van, a SUMO-bináris és a Python-kötés (`traci`, `sumolib`, `libsumo`) garantáltan azonos verziójú. Egy idegen gépen ugyanaz a parancs ugyanazt adja.
- **Nincs sudo, nincs rendszerszintű változás.** Minden a projekt `.venv` mappájában él, a régi apt-os SUMO-t nem kell eltávolítani.
- **libsumo.** Python 3.14-re (cp314) van kész `libsumo` 1.28.0 wheel, így az M5-ös gyors kötegelt futtatás is ugyanebből a venv-ből megy.

**Kompromisszumok, amiket vállalunk:**

- A `SUMO_HOME`-ot nekünk kell a venv-re állítani, mert az `/etc/profile.d/sumo.sh` az apt-os 1.25-re mutat. Ezt a `scripts/setup_env.sh` intézi (az `activate` végére írja a felülírást). Venv nélkül, új terminálban újra az 1.25 látszik: ez szándékos.
- A pip-es csomagban nincs `docs/` (a hivatalos tutorial-példák). A beépített `tools/game/` példák viszont benne vannak, a hello world ezt használja.
- A terv Python 3.12-t írt, a gépen 3.14.4 van. Maradunk a 3.14-nél, minden szükséges wheel létezik hozzá.

## 2. Telepítés lépésenként

Minden parancs **WSL terminálban** fut.

```bash
# 1) Projektmappa a Linux fájlrendszeren (nem /mnt/c alatt!)
mkdir -p ~/projects && cd ~/projects
git clone https://github.com/Bar0503/V2Xzoldhullam.git
cd V2Xzoldhullam

# 2) venv + függőségek + SUMO_HOME-felülírás
bash scripts/setup_env.sh

# 3) Aktiválás (minden új terminálban)
source .venv/bin/activate
```

Ellenőrzés (aktivált venv, a repó gyökeréből); ezek a kimenetek ezen a gépen születtek:

| Ellenőrzés | Eredmény |
| --- | --- |
| `sumo --version` | `Eclipse SUMO sumo 1.28.0` ✅ |
| `echo $SUMO_HOME` | `~/projects/V2Xzoldhullam/.venv/lib/python3.14/site-packages/sumo`, a `tools/` létezik ✅ |
| `python -c "import traci, sumolib"` | hiba nélkül lefut (a `libsumo` is) ✅ |
| `python examples/hello_traci.py --gui` | a sumo-gui elindult WSLg-n, 100 lépés után kilépett (exit 0) ✅ – az ablakot szemmel kell megerősíteni |
| git repó + README + `.gitignore` | kész, feltöltve a GitHubra ✅ |

Git: a `user.name` / `user.email` a WSL-ben már be volt állítva, a GitHub-hitelesítést a `gh` intézi (`gh auth status`).

VS Code: a WSL kiegészítővel nyisd meg a mappát (`code .` a WSL terminálból), majd *Python: Select Interpreter* → `.venv/bin/python`.

## 3. TraCI hello world

Fájl: `examples/hello_traci.py`. A SUMO beépített `tools/game/cross.sumocfg` példáján fut: egyetlen lámpás, négyágú kereszteződés, 0,2 s-os lépésközzel, tehát 100 lépés = 20 s szimulációs idő.

```bash
python examples/hello_traci.py          # fej nélkül
python examples/hello_traci.py --gui    # SUMO-GUI-val
```

Mit csinál, részenként:

| Rész | Mit csinál és miért |
| --- | --- |
| `from __future__ import annotations` | a típusannotációk ne fussanak le importkor; a `list[str]`-féle jelölés mindenhol működik |
| `import traci` | a TraCI kliens: TCP-n keresztül vezérli a külön folyamatként futó SUMO-t |
| `EXAMPLE_CONFIG`, `DEFAULT_STEPS`, `SEED`, `PRINT_EVERY`, `GUI_DELAY_MS` | nevesített konstansok a mágikus számok helyett (projekt szabály) |
| `example_config()` | a `SUMO_HOME`-ból rakja össze a példa útját; ha nincs aktivált venv, érthető hibaüzenettel kilép, nem egy rejtélyes `FileNotFoundError`-ral |
| `build_command(gui)` | egy helyen dől el a bináris: `sumo` vagy `sumo-gui`. Ez már a későbbi szabály előképe: GUI-demó és mérés ugyanazzal a logikával, csak a bináris tér el |
| `"--seed", str(SEED)` | fix véletlenmag: két futás bitre azonos (a GUI-s és a fej nélküli kimenet is egyezett) |
| `"--no-step-log"` | kikapcsolja a SUMO lépésenkénti konzolkiírását, hogy a mi sorainkat lássuk |
| `--start --quit-on-end --delay` | csak GUI-ban: azonnal induljon (ne várjon a Play gombra), a `traci.close()` után záródjon be, és lépésenként 100 ms-ot várjon, hogy szemmel követhető legyen |
| `traci.start(cmd)` | elindítja a SUMO-t szerverként egy szabad porton, és csatlakozik hozzá. A „Retrying in 1 seconds” üzenet normális: a kliens megvárja, míg a SUMO felnyitja a portot |
| `traci.getVersion()` | `(API-verzió, SUMO-verzió)`; gyors bizonyíték, hogy tényleg az 1.28 fut |
| `traci.simulationStep()` | egy lépéssel (0,2 s) előre viszi a szimulációt; ez a fő ciklus szíve, a `runner.py` is erre épül majd |
| `traci.simulation.getTime()` | az aktuális szimulációs idő másodpercben |
| `traci.vehicle.getIDCount()` | hány jármű van most a hálózaton |
| `try / finally: traci.close()` | hiba esetén is lezárja a kapcsolatot, különben a SUMO-folyamat (és a GUI-ablak) árván maradna |

Alternatívák: a `traci.start` helyett `import libsumo as traci` ugyanezzel a kóddal, külön folyamat és TCP nélkül, sokkal gyorsabban fut, de GUI nélkül. Ezt az M5-ben kapcsoljuk be.

Várt kimenet (részlet):

```text
Kapcsolódva: SUMO 1.28.0 (TraCI API 22)
lépés   0 | t =   0.2 s | járművek a hálózaton: 2
lépés  10 | t =   2.2 s | járművek a hálózaton: 4
...
lépés  90 | t =  18.2 s | járművek a hálózaton: 8
```

## 4. ALLAPOT.md az M0 lezárásakor

Az alábbi szöveg a Project knowledge-beli `ALLAPOT.md`-be kerül (a helyi másolat már frissítve):

```markdown
## Hol tartunk
- Aktuális mérföldkő: M1 – Debreceni hálózat (következik)

## Kész
- M0 – Környezet: SUMO 1.28.0 pip-pel (eclipse-sumo) a venv-ben, Python 3.14.4, WSLg működik,
  TraCI hello world (examples/hello_traci.py) fut fej nélkül és GUI-val, repó a GitHubon
  (Bar0503/V2Xzoldhullam), helye a WSL-ben: ~/projects/V2Xzoldhullam

## Fontos döntések
- Telepítés: pip (eclipse-sumo 1.28.0) a venv-be, nem apt: rögzített verzió, nincs sudo,
  libsumo cp314 wheel elérhető. SUMO_HOME-ot a scripts/setup_env.sh állítja a venv-re.
- Python 3.14.4 marad (a tervben 3.12 szerepelt; minden wheel létezik hozzá)
```
