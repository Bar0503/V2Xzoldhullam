#!/usr/bin/env bash
# Python-venv létrehozása és a függőségek telepítése.
# Futtatás: WSL terminálban, a repó gyökeréből:  bash scripts/setup_env.sh
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$REPO_ROOT/.venv"
MARKER="# v2x-glosa: SUMO_HOME a venv-beli SUMO-ra mutat"

python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$REPO_ROOT/requirements.txt"

# Az apt-os SUMO (ha van) az /etc/profile.d/sumo.sh-ban a saját SUMO_HOME-ját állítja be.
# Aktivált venv mellett a pip-es SUMO 1.28 tools/ mappáját akarjuk látni, ezért az
# activate szkript végére egyszer hozzáírjuk a felülírást.
SUMO_HOME_PIP="$("$VENV_DIR/bin/python" -c 'import sumo; print(sumo.SUMO_HOME)')"
if ! grep -qF "$MARKER" "$VENV_DIR/bin/activate"; then
    printf '\n%s\nexport SUMO_HOME="%s"\n' "$MARKER" "$SUMO_HOME_PIP" >> "$VENV_DIR/bin/activate"
fi

echo "Kész. Aktiválás: source .venv/bin/activate"
echo "SUMO_HOME aktiválás után: $SUMO_HOME_PIP"
