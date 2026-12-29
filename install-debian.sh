#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if ! command -v apt-get >/dev/null 2>&1; then
  echo "Bu kurulum dosyası Debian tabanlı dağıtımlar içindir (apt-get bulunamadı)." >&2
  exit 1
fi
exec ./install.sh "$@"
