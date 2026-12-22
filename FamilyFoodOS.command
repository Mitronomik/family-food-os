#!/bin/bash
set -eu
cd "$(dirname "$0")"
umask 077
export AI_ENABLED=false
export PYTHONPATH="$PWD/backend:$PWD"
venv="$HOME/.family-food-os/runtime"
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
