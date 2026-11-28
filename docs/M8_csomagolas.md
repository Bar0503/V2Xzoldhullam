# M8 – Csomagolás

Dátum: 2026-11-28

## Mi készült el

- **Demó-GIF** (`docs/media/demo.gif`, 130 képkocka, 3,8 MB) a README tetején. Az `experiments/record_demo.py` egy követett GLOSA-járművet (`corridor_EB.20`, 100% penetráció, v_min 3) rögzít a sumo-gui-ból. A képkockákat a `traci.gui.screenshot` menti, az összefűzés Pillow-val történik, így ffmpeg nem kell. A runner ehhez egy általános `on_step(idő)` visszahívást kapott.
- **LICENSE**: MIT a forráskódra (Barni döntése). Az OSM-ből származó térképadat ODbL alatt marad, forrásmegjelöléssel (LICENSE és README).
- **Végleges README**: demó és jelmagyarázat („Mit látsz”), eredménytáblázat és fő ábrák, gyorsindítás, parancstáblázat, felépítés, feltételezések és korlátok, licenc.
- A git-történetet nem írtuk át: a commitok mérföldkövenként rendezettek, és már fent vannak a GitHubon (force push nem kellett).

## A „15 perces” próba

Friss klón egy üres mappába (`/tmp/v2x_fresh`), lépésenként a README gyorsindítása szerint:

| Lépés | Eredmény |
| --- | --- |
| `git clone` | 1 s |
| `bash scripts/setup_env.sh` | 17 s (pip-gyorsítótárral; üres gépen a letöltés miatt pár perc) |
| `sumo --version`, `SUMO_HOME` | 1.28.0, a venv-beli SUMO-ra mutat ✅ |
| `python -m pytest` | 31/31 ✅ |
| `python -m v2x_glosa.runner` | lefut ✅ |
| `--record S1 --penetration 1.0 --v-min 3` | 1,24 megállás, bitre azonos a fejlesztői géppel ✅ |
| `python experiments/run_batch.py --only S0` + `aggregate.py` | 2,67 ± 0,05, **pontosan megegyezik** a repóban lévő `results/summary.csv`-vel ✅ |
| Összesen | kb. 1 perc 40 s |

A GUI-s parancsot a fejlesztői gépen ellenőriztük (WSLg). Egy idegen gépen a feltétel a WSL2 + Ubuntu és a `python3-venv` csomag (README).

Megjegyzés: az `analysis/aggregate.py` az `output/` mappában lévő futásokból írja újra a `results/summary.csv`-t. Ha valaki csak néhány forgatókönyvet futtat, a CSV is csak azokat fogja tartalmazni.
