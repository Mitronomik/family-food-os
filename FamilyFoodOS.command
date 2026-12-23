#!/bin/bash
set -eu
cd "$(dirname "$0")"
umask 077
export AI_ENABLED=false
export PYTHONPATH="$PWD/backend:$PWD"
if [ -d "$PWD/.family-data" ]; then
  export FAMILY_WEEK_HOME="${FAMILY_WEEK_HOME:-$PWD/.family-data}"
fi
venv="${FAMILY_WEEK_HOME:-$HOME/.family-food-os}/runtime"
for candidate in "$venv/bin/python" python3.13 python3.12 python3 "$PWD/backend/.venv/bin/python"; do
  if "$candidate" -c 'import sys, uvicorn, openpyxl, app.family_web; assert sys.version_info >= (3,12)' 2>/dev/null; then
    exec "$candidate" -m app.family_web
  fi
done
if [ ! -x "$venv/bin/python" ]; then
  for candidate in python3.13 python3.12 python3 "$PWD/backend/.venv/bin/python"; do
    if "$candidate" -c 'import sys; assert sys.version_info >= (3,12)' 2>/dev/null; then
      "$candidate" -m venv "$venv"
      break
    fi
  done
fi
if [ ! -x "$venv/bin/python" ]; then
  echo "Для запуска нужен Python 3.12 или новее"
  exit 1
fi
if ! "$venv/bin/python" -c 'import uvicorn, sqlalchemy, fastapi, openpyxl, pypdf' 2>/dev/null; then
  "$venv/bin/python" -m pip install ./backend openpyxl pypdf
fi
exec "$venv/bin/python" -m app.family_web
