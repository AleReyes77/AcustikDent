#!/usr/bin/env bash
# Prepara lo que falte y enciende AcustikDent. Sirve en Linux, macOS y WSL.
# Con «vista» no enciende nada: guarda una copia del sitio para Go Live.
set -euo pipefail
cd "$(dirname "$0")/.."
puerto="${PORT:-5590}"
venv="${ACUSTIKDENT_VENV:-$HOME/.venvs/acustikdent}"

if [ ! -x "$venv/bin/python" ]; then
  echo "Creando el entorno de Python en $venv"
  if command -v uv >/dev/null; then uv venv --quiet "$venv"; else python3 -m venv "$venv"; fi
fi
if ! "$venv/bin/python" -c "import django, whitenoise, dj_database_url, PIL" 2>/dev/null; then
  echo "Instalando Django"
  if command -v uv >/dev/null; then
    uv pip install --quiet --python "$venv/bin/python" -r requirements.txt
  else
    "$venv/bin/python" -m pip install --quiet -r requirements.txt
  fi
fi

export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.dev}"
"$venv/bin/python" manage.py migrate --verbosity 0
"$venv/bin/python" manage.py poblar --demo
if [ "${1:-}" = "vista" ]; then exec "$venv/bin/python" manage.py vista; fi
echo "AcustikDent lista en http://localhost:$puerto"
exec "$venv/bin/python" manage.py runserver "0.0.0.0:$puerto"
