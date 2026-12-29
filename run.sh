#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
APP_DIR="$HOME/.local/share/video-indirici"
if [[ -x "$APP_DIR/.venv/bin/python" ]]; then
  if [[ -f app.py ]]; then
    install -m 0644 app.py "$APP_DIR/app.py"
  fi
  exec "$APP_DIR/.venv/bin/python" "$APP_DIR/app.py" "$@"
fi
if [[ -x .venv/bin/python ]]; then
  exec .venv/bin/python app.py "$@"
fi
if [[ ! -x .venv/bin/python ]]; then
  echo "Önce ./install.sh dosyasını çalıştırın." >&2
  exit 1
fi
